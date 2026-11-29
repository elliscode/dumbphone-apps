from dumbphoneapps.dumbphoneapps_logger import log

import json
import traceback

from dumbphoneapps.discord import (
    discord_route,
    set_discord_token_route,
    get_dm_channels,
)
from dumbphoneapps.food_diary import (
    get_day_route,
    search_route,
    add_route,
    create_food_route,
    delete_route,
    get_serving_route,
    set_serving_route,
    create_serving_route,
    get_food_route,
    set_food_route,
)
from dumbphoneapps.grocery_list import (
    getlist_route,
    additem_route,
    deleteitem_route,
    setcrossedoff_route,
    setlistorder_route,
    acceptsharelist_route,
    cleanuplist_route,
    deletelist_route
)
from dumbphoneapps.notes import (
    get_notes_route,
    set_note_route,
    delete_note_route,
)
from dumbphoneapps.one_offs import (
    twilio_route,
    share_location_route,
    get_location_route,
    get_maps_key_route,
    get_authenticated_maps_key_route,
    generate_presigned_post,
    generate_presigned_get,
    acknowledge_presigned_post_success_route,
    gather_uploaded_items_route,
    bookmarks_sync_route,
)
from dumbphoneapps.connections import (
    get_connections_route,
    get_guesses_route,
    set_guesses_route,
    get_connections_sports_route,
    get_guesses_sports_route,
    set_guesses_sports_route,
    run_connections_backfill,
)
from dumbphoneapps.quiz_diary import (
    get_questions_route,
    set_questions_route,
    set_answers_route,
    get_answers_route,
    get_report_data_route,
)
from dumbphoneapps.utils import (
    otp_route,
    login_route,
    path_equals,
    format_response,
    ios_cookie_refresh_route,
    path_starts_with,
    clear_all_tokens_route,
    logged_in_check_route,
    get_ip_geo_api_key,
)
from dumbphoneapps.weather import get_forecast_route
from dumbphoneapps.tenor import (
    tenor_search_route,
)
from dumbphoneapps.sms_scheduler import (
    schedule_sms_route,
)
from dumbphoneapps.reminders import (
    create_reminder_route,
    get_reminders_route,
    skip_reminder_route,
    defer_reminder_route,
    delete_reminder_route,
    dispatch_reminder_event,
)
from dumbphoneapps.directions import directions_sync_route
from dumbphoneapps.thermostat import (
    get_token_from_code_route,
    get_token_from_existing_refresh_token_route,
)
from dumbphoneapps.timestamp_logger import (
    set_timestamps_route,
    get_timestamps_route,
    get_values_route,
    add_value_route,
    get_timestamp_report_data_route,
    delete_timestamp_value,
)


def lambda_handler(event, context):
    # Invoked directly by EventBridge Scheduler rather than API Gateway. Kept
    # outside the try below so failures raise and Lambda retries the dispatch
    if "reminder_dispatch" in event:
        print(json.dumps(event))
        return dispatch_reminder_event(event["reminder_dispatch"], context.aws_request_id)
    # Also invoked directly by EventBridge Scheduler, see docs/connections-backfill.md
    if "connections_backfill" in event:
        print(json.dumps(event))
        return run_connections_backfill(event["connections_backfill"])
    try:
        if not path_equals(event=event, method="POST", path="/one-offs/share-location"):
            print(json.dumps(event))
        result = route(event)
        return result
    except Exception:
        traceback.print_exc()
        return format_response(event=event, http_code=500, body="Internal server error")


# Only using POST because I want to prevent CORS preflight checks, and setting a
# custom header counts as "not a simple request" or whatever, so I need to pass
# in the CSRF token (don't want to pass as a query parameter), so that really
# only leaves POST as an option, as GET has its body removed by AWS somehow
#
# see https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#simple_requests
def route(event):
    if path_equals(event=event, method="POST", path="/otp"):
        return otp_route(event)
    if path_equals(event=event, method="POST", path="/login"):
        return login_route(event)
    if path_equals(event=event, method="POST", path="/logout-all"):
        return clear_all_tokens_route(event)
    if path_equals(event=event, method="POST", path="/logged-in-check"):
        return logged_in_check_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/get-list"):
        return getlist_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/add-item"):
        return additem_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/delete-item"):
        return deleteitem_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/delete-list"):
        return deletelist_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/set-crossed-off"):
        return setcrossedoff_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/set-list-order"):
        return setlistorder_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/accept-share-list"):
        return acceptsharelist_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/clean-up-list"):
        return cleanuplist_route(event)
    if path_equals(event=event, method="POST", path="/grocery-list/delete-list"):
        return deletelist_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/get-day"):
        return get_day_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/search"):
        return search_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/add"):
        return add_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/create-food"):
        return create_food_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/delete"):
        return delete_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/get-serving"):
        return get_serving_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/set-serving"):
        return set_serving_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/create-serving"):
        return create_serving_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/get-food"):
        return get_food_route(event)
    if path_equals(event=event, method="POST", path="/food-diary/set-food"):
        return set_food_route(event)
    if path_equals(event=event, method="POST", path="/ios-cookie-refresh"):
        return ios_cookie_refresh_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/twilio"):
        return twilio_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/share-location"):
        return share_location_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/get-location"):
        return get_location_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/get-maps-key"):
        return get_maps_key_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/get-authenticated-maps-key"):
        return get_authenticated_maps_key_route(event)
    if path_equals(event=event, method="POST", path="/weather/get-forecast"):
        return get_forecast_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/generate-presigned-post"):
        return generate_presigned_post(event)
    if path_equals(event=event, method="POST", path="/one-offs/generate-presigned-get"):
        return generate_presigned_get(event)
    if path_equals(event=event, method="POST", path="/one-offs/acknowledge-presigned-post-success"):
        return acknowledge_presigned_post_success_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/get-uploaded-items"):
        return gather_uploaded_items_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/bookmarks/sync"):
        return bookmarks_sync_route(event)
    if path_equals(event=event, method="POST", path="/directions/sync"):
        return directions_sync_route(event)
    if path_equals(event=event, method="POST", path="/set-discord-token"):
        return set_discord_token_route(event)
    if path_equals(event=event, method="POST", path="/get-discord-dm-channels"):
        return get_dm_channels(event)
    if path_equals(event=event, method="POST", path="/quiz-diary/get-questions"):
        return get_questions_route(event)
    if path_equals(event=event, method="POST", path="/quiz-diary/set-questions"):
        return set_questions_route(event)
    if path_equals(event=event, method="POST", path="/quiz-diary/get-answers"):
        return get_answers_route(event)
    if path_equals(event=event, method="POST", path="/quiz-diary/set-answers"):
        return set_answers_route(event)
    if path_equals(event=event, method="POST", path="/quiz-diary/get-report-data"):
        return get_report_data_route(event)
    if path_equals(event=event, method="POST", path="/notes/get"):
        return get_notes_route(event)
    if path_equals(event=event, method="POST", path="/notes/set"):
        return set_note_route(event)
    if path_equals(event=event, method="POST", path="/notes/delete"):
        return delete_note_route(event)
    if path_equals(event=event, method="POST", path="/tenor/search"):
        return tenor_search_route(event)
    if path_equals(event=event, method="POST", path="/scheduler/set"):
        return schedule_sms_route(event)
    if path_equals(event=event, method="POST", path="/preventable-reminders/create"):
        return create_reminder_route(event)
    if path_equals(event=event, method="POST", path="/preventable-reminders/get"):
        return get_reminders_route(event)
    if path_equals(event=event, method="POST", path="/preventable-reminders/skip"):
        return skip_reminder_route(event)
    if path_equals(event=event, method="POST", path="/preventable-reminders/defer"):
        return defer_reminder_route(event)
    if path_equals(event=event, method="POST", path="/preventable-reminders/delete"):
        return delete_reminder_route(event)
    if path_equals(event=event, method="POST", path="/thermostat/get-token-from-code"):
        return get_token_from_code_route(event)
    if path_equals(event=event, method="POST", path="/thermostat/get-token-from-existing-refresh-token"):
        return get_token_from_existing_refresh_token_route(event)
    if path_equals(event=event, method="POST", path="/timestamps/set-timestamps"):
        return set_timestamps_route(event)
    if path_equals(event=event, method="POST", path="/timestamps/get-timestamps"):
        return get_timestamps_route(event)
    if path_equals(event=event, method="POST", path="/timestamps/get-values"):
        return get_values_route(event)
    if path_equals(event=event, method="POST", path="/timestamps/add-value"):
        return add_value_route(event)
    if path_equals(event=event, method="POST", path="/timestamps/delete-value"):
        return delete_timestamp_value(event)
    if path_equals(event=event, method="POST", path="/timestamps/get-report-data"):
        return get_timestamp_report_data_route(event)
    if path_equals(event=event, method="POST", path="/one-offs/get-ip-geo-api-key"):
        return get_ip_geo_api_key(event)
    if path_equals(event=event, method="POST", path="/connections/get-connections"):
        return get_connections_route(event)
    if path_equals(event=event, method="POST", path="/connections/get-guesses"):
        return get_guesses_route(event)
    if path_equals(event=event, method="POST", path="/connections/set-guesses"):
        return set_guesses_route(event)
    if path_equals(event=event, method="POST", path="/connections/get-connections-sports"):
        return get_connections_sports_route(event)
    if path_equals(event=event, method="POST", path="/connections/get-guesses-sports"):
        return get_guesses_sports_route(event)
    if path_equals(event=event, method="POST", path="/connections/set-guesses-sports"):
        return set_guesses_sports_route(event)
    if path_starts_with(event=event, method="POST", path="/discord/"):
        return discord_route(event)

    return format_response(event=event, http_code=404, body="No matching route found")
