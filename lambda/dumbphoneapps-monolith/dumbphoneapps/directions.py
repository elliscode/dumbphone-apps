import time

from .one_offs import merge_bookmarks, purge_expired_tombstones
from .utils import (
    authenticate,
    format_response,
    python_obj_to_dynamo_obj,
    dynamo,
    TABLE_NAME,
    dynamo_obj_to_python_obj,
)

DIRECTIONS_HISTORY_KEY = "directions_history"
DIRECTIONS_HISTORY_LIMIT = 10
DIRECTIONS_MAX_FIELD_LENGTH = 500
# the client id is encodeURIComponent(origin + "\0" + destination), which can expand each character
DIRECTIONS_MAX_ID_LENGTH = 10000


def get_directions_data(phone):
    response = dynamo.get_item(
        Key=python_obj_to_dynamo_obj({"key1": DIRECTIONS_HISTORY_KEY, "key2": phone}),
        TableName=TABLE_NAME,
    )
    if "Item" in response:
        return dynamo_obj_to_python_obj(response["Item"])
    return {"key1": DIRECTIONS_HISTORY_KEY, "key2": phone, "routes": []}


def set_directions_data(phone, routes):
    python_data = {"key1": DIRECTIONS_HISTORY_KEY, "key2": phone, "routes": routes}
    dynamo.put_item(
        TableName=TABLE_NAME,
        Item=python_obj_to_dynamo_obj(python_data),
    )
    return python_data


def sanitize_route(route):
    if not isinstance(route, dict):
        return None
    fields = {}
    for name, max_length in (
        ("id", DIRECTIONS_MAX_ID_LENGTH),
        ("origin", DIRECTIONS_MAX_FIELD_LENGTH),
        ("destination", DIRECTIONS_MAX_FIELD_LENGTH),
    ):
        value = route.get(name)
        if not isinstance(value, str) or not value or len(value) > max_length:
            return None
        fields[name] = value
    try:
        updated_time = int(route.get("updatedTime", 0))
    except (TypeError, ValueError):
        return None
    fields["updatedTime"] = updated_time
    fields["status"] = "Deleted" if route.get("status") == "Deleted" else "Active"
    return fields


def normalize_route(route):
    # dynamo_obj_to_python_obj deserializes numbers as Decimal, which json can't serialize
    route["updatedTime"] = int(route.get("updatedTime", 0))
    route["status"] = route.get("status", "Active")
    return route


def enforce_limit(routes, now_ms):
    active = sorted(
        (route for route in routes if route["status"] != "Deleted"),
        key=lambda route: route["updatedTime"],
        reverse=True,
    )
    # turn overflow into tombstones so other browsers drop them instead of re-adding them
    for route in active[DIRECTIONS_HISTORY_LIMIT:]:
        route["status"] = "Deleted"
        route["updatedTime"] = now_ms
    return routes


@authenticate
def directions_sync_route(event, user_data, body):
    phone = user_data["key2"]
    client_routes = body.get("routes", [])
    if not isinstance(client_routes, list):
        return format_response(
            event=event,
            http_code=400,
            body="routes must be a list",
            user_data=user_data,
        )

    client_routes = [route for route in map(sanitize_route, client_routes) if route is not None]
    server_routes = [normalize_route(route) for route in get_directions_data(phone).get("routes", [])]

    merged = merge_bookmarks(server_routes, client_routes)
    purged = purge_expired_tombstones(merged)
    limited = enforce_limit(purged, int(time.time() * 1000))

    set_directions_data(phone, limited)

    return format_response(
        event=event,
        http_code=200,
        body={"routes": limited},
        user_data=user_data,
    )
