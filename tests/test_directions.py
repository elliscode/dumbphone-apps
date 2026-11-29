import decimal
import json
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("DYNAMODB_TABLE_NAME", "test-table")
os.environ.setdefault("DOMAIN_NAMES", "https://dpa.test")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda", "dumbphoneapps-monolith"))

from dumbphoneapps import directions, utils  # noqa: E402
from dumbphoneapps.utils import dynamo_obj_to_python_obj, python_obj_to_dynamo_obj  # noqa: E402

NOW_MS = 1_800_000_000_000
USER = "2125550001"


class FakeDynamo:
    def __init__(self):
        self.items = {}

    def get_item(self, TableName, Key):
        key = dynamo_obj_to_python_obj(Key)
        item = self.items.get((key["key1"], key["key2"]))
        return {"Item": item} if item is not None else {}

    def put_item(self, TableName, Item):
        python_item = dynamo_obj_to_python_obj(Item)
        self.items[(python_item["key1"], python_item["key2"])] = Item


def route(id, updated_time, status="Active", origin=None, destination=None):
    return {
        "id": id,
        "origin": origin or f"origin-{id}",
        "destination": destination or f"destination-{id}",
        "status": status,
        "updatedTime": updated_time,
    }


class DirectionsSyncTestCase(unittest.TestCase):
    def setUp(self):
        self.dynamo = FakeDynamo()
        token = {"key1": "token-a", "key2": "token-a", "csrf": "csrf", "user": USER, "expiration": 2**40}
        patches = [
            mock.patch.object(directions, "dynamo", self.dynamo),
            mock.patch.object(directions.time, "time", lambda: NOW_MS / 1000),
            mock.patch.object(utils, "get_token", lambda t: token if t == "token-a" else None),
            mock.patch.object(utils, "get_active_tokens", lambda user: {"tokens": {"token-a": 2**40}}),
            mock.patch.object(utils, "get_user_data", lambda user: {"key1": "user", "key2": user}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def sync(self, routes):
        event = {
            "headers": {"cookie": "dumbphoneapps-auth-token=token-a", "origin": "https://dpa.test"},
            "body": json.dumps({"csrf": "csrf", "routes": routes}),
        }
        response = directions.directions_sync_route(event)
        body = json.loads(response["body"])
        return response["statusCode"], body

    def stored(self):
        item = self.dynamo.items[(directions.DIRECTIONS_HISTORY_KEY, USER)]
        return dynamo_obj_to_python_obj(item)["routes"]

    def by_id(self, routes):
        return {r["id"]: r for r in routes}

    def test_merges_two_clients_newest_wins(self):
        self.sync([route("a", NOW_MS - 100), route("b", NOW_MS - 90)])
        code, body = self.sync([route("a", NOW_MS - 10, origin="new"), route("c", NOW_MS - 50)])
        self.assertEqual(code, 200)
        routes = self.by_id(body["routes"])
        self.assertEqual(set(routes), {"a", "b", "c"})
        self.assertEqual(routes["a"]["origin"], "new")

        _, body = self.sync([route("a", NOW_MS - 500, origin="stale")])
        self.assertEqual(self.by_id(body["routes"])["a"]["origin"], "new")

    def test_tombstone_from_one_client_removes_for_another(self):
        self.sync([route("a", NOW_MS - 100)])
        self.sync([route("a", NOW_MS - 10, status="Deleted")])
        _, body = self.sync([route("a", NOW_MS - 100)])
        self.assertEqual(self.by_id(body["routes"])["a"]["status"], "Deleted")

    def test_limit_turns_oldest_overflow_into_tombstones(self):
        routes = [route(f"r{i}", NOW_MS - 1000 + i) for i in range(12)]
        _, body = self.sync(routes)
        active = [r for r in body["routes"] if r["status"] == "Active"]
        deleted = [r for r in body["routes"] if r["status"] == "Deleted"]
        self.assertEqual(len(active), 10)
        self.assertEqual({r["id"] for r in deleted}, {"r0", "r1"})
        self.assertTrue(all(r["updatedTime"] == NOW_MS for r in deleted))

    def test_non_list_routes_is_400(self):
        code, _ = self.sync("nope")
        self.assertEqual(code, 400)

    def test_invalid_entries_are_dropped(self):
        _, body = self.sync(
            [
                route("ok", NOW_MS),
                {"id": "missing-destination", "origin": "x", "updatedTime": NOW_MS},
                route("too-long", NOW_MS, origin="x" * 501),
                route("bad-time", "soon"),
                "not a dict",
            ]
        )
        self.assertEqual([r["id"] for r in body["routes"]], ["ok"])

    def test_decimal_times_from_dynamo_come_back_as_ints(self):
        self.dynamo.items[(directions.DIRECTIONS_HISTORY_KEY, USER)] = python_obj_to_dynamo_obj(
            {
                "key1": directions.DIRECTIONS_HISTORY_KEY,
                "key2": USER,
                "routes": [route("a", decimal.Decimal(NOW_MS - 5))],
            }
        )
        code, body = self.sync([])
        self.assertEqual(code, 200)
        self.assertEqual(body["routes"][0]["updatedTime"], NOW_MS - 5)
        self.assertIsInstance(self.stored()[0]["updatedTime"], decimal.Decimal)


if __name__ == "__main__":
    unittest.main()
