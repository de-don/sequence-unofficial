"""Declarative endpoint registry: the single source of truth for what the client knows.

Adding a captured endpoint = one line here + one wrapper method in ``resources/`` + one fixture.
``tools/gen_docs.py`` renders this registry (plus the samples) into ``docs/api.md``.
"""

from __future__ import annotations

import string
from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

from .models import (
    AccountStatus,
    Activity,
    Category,
    CustomTestProgress,
    CustomTestSummary,
    Dashboard,
    ExerciseLibraryItem,
    ExperimentalFeatures,
    Goal,
    GoalSummary,
    Preferences,
    ScheduleDay,
    SequenceModel,
    Settings,
    SignIn,
    StravaStatus,
    TheCragStatus,
    WeeklyMetric,
)

M = TypeVar("M", bound=SequenceModel)

Status = Literal["verified", "experimental"]
Returns = Literal["one", "list", "json"]
VERIFIED_ON = "2026-11-25"  # date of the capture the samples come from
WRITES_VERIFIED_ON = "2026-12-17"  # live round trip of every write on a throwaway workout/test


@dataclass(frozen=True)
class Endpoint(Generic[M]):
    """One API operation.

    ``status="verified"``: request and response shape seen in a capture (on ``verified_on``).
    ``status="experimental"``: seen only partially; a warning is logged when it is called.
    ``returns``: ``"one"`` -> ``model``; ``"list"`` -> ``list[model]``; ``"json"`` -> plain JSON.
    """

    name: str
    method: str
    path: str  # may contain {placeholders}
    resource: str  # the client attribute it belongs to; also an accepted list-wrapper key
    model: type[M] | None = None
    returns: Returns = "one"
    query: tuple[str, ...] = ()  # query parameters seen in captures
    status: Status = "verified"
    verified_on: str | None = VERIFIED_ON
    note: str | None = None
    auth: bool = False  # the login call itself: not a "write", never needs a session
    destructive: bool = False  # needs confirm=<value of confirm_param>
    confirm_param: str | None = None
    sample: str | None = None  # "METHOD path" key into docs/samples, defaults to method + path

    def __post_init__(self) -> None:
        if not self.destructive:
            return
        if self.method == "GET":
            raise ValueError(f"{self.name}: a GET endpoint cannot be destructive")
        if self.confirm_param is None or self.confirm_param not in self.placeholders:
            raise ValueError(
                f"{self.name}: destructive endpoints need a confirm_param that is a path placeholder"
            )

    @property
    def placeholders(self) -> frozenset[str]:
        """Names of the ``{placeholders}`` in ``path``."""
        return frozenset(name for _, name, _, _ in string.Formatter().parse(self.path) if name)

    @property
    def is_write(self) -> bool:
        return self.method != "GET" and not self.auth

    @property
    def sample_key(self) -> str:
        return self.sample or f"{self.method} {self.path}"


def _ep(name: str, path: str, resource: str, model: type[M] | None = None, **kw: Any) -> Endpoint[M]:
    return Endpoint(name, "GET", path, resource, model, **kw)


def _w(
    name: str, method: str, path: str, resource: str, model: type[M] | None = None, **kw: Any
) -> Endpoint[M]:
    """A write endpoint (captured and live round-tripped on a throwaway object on 2026-12-17)."""
    kw.setdefault("returns", "one" if model else "json")
    kw.setdefault("verified_on", WRITES_VERIFIED_ON)
    return Endpoint(name, method, path, resource, model, **kw)


def _del(name: str, path: str, resource: str, **kw: Any) -> Endpoint[Any]:
    return _w(name, "DELETE", path, resource, destructive=True, confirm_param="id", **kw)


SIGNIN = Endpoint("signin", "POST", "/signin", "account", SignIn, auth=True)
ACCOUNT_STATUS = _ep("account_status", "/accounts/status", "account", AccountStatus)
ACCOUNT_PREFERENCES = _ep("account_preferences", "/accounts/get_preferences", "account", Preferences)
ACCOUNT_SETTINGS = _ep("account_settings", "/accounts/get_settings", "account", Settings)
EXPERIMENTAL_FEATURES = _ep(
    "experimental_features", "/api/v1/experimental_features", "account", ExperimentalFeatures
)
STRAVA_STATUS = _ep("strava_status", "/api/v1/strava/status", "account", StravaStatus)
THE_CRAG_STATUS = _ep("the_crag_status", "/api/v1/the_crag/status", "account", TheCragStatus)
COACHING_CONVERSATIONS: Endpoint[Any] = _ep(
    "coaching_conversations",
    "/api/v1/coaching/messages/conversations",
    "account",
    returns="json",
    status="experimental",
    note="HTTP 200 observed live on 2026-11-25, but the body was empty ([]), so its shape is unknown",
)
ACTIVITIES_LIST = _ep(
    "activities_list",
    "/api/v1/activities",
    "activities",
    Activity,
    returns="list",
    query=("skip_widgets",),
    status="verified",
    verified_on=VERIFIED_ON,
    note="full response observed live on 2026-11-25; skip_widgets=1 sends empty dicts for "
    "widgets/measures instead of lists",
)
ACTIVITY_GET = _ep("activity_get", "/api/v1/activities/{id}", "activities", Activity)
CATEGORIES_LIST = _ep("categories_list", "/api/v1/categories", "categories", Category, returns="list")
EXERCISES_LIST = _ep(
    "exercises_list",
    "/api/v1/exercise_library_items",
    "exercises",
    ExerciseLibraryItem,
    returns="list",
    status="verified",
    verified_on=VERIFIED_ON,
    note="full response observed live on 2026-11-25; items parse as ExerciseLibraryItem; "
    "no pagination parameters known",
)
SCHEDULES_USER_MONTH = _ep(
    "schedules_user_month",
    "/api/v1/schedules/user_month",
    "schedules",
    ScheduleDay,
    returns="list",
    query=("start_date_of_period",),
    note="start_date_of_period looks like the Monday of the first grid week; grid length unverified",
)
TESTS_LIST = _ep("tests_list", "/api/v1/custom_test_progress", "tests", CustomTestSummary, returns="list")
TEST_PROGRESS = _ep(
    "test_progress", "/api/v1/custom_test_templates/{id}/progress", "tests", CustomTestProgress
)
DASHBOARD = _ep("dashboard", "/api/v1/dashboard", "dashboard", Dashboard)
METRICS_ACTIVITY_ALL_TIME: Endpoint[Any] = _ep(
    "metrics_activity_all_time",
    "/api/v1/metrics/activity_all_time",
    "metrics",
    returns="json",
    query=("activity_id",),
    status="experimental",
    note="HTTP 200 observed live on 2026-11-25, but the body was empty ({}), so its shape is unknown",
)
METRICS_ACTIVITY_LIST: Endpoint[Any] = _ep(
    "metrics_activity_list",
    "/api/v1/metrics/activity_list",
    "metrics",
    returns="json",
    query=("activity_id",),
    status="experimental",
    note="HTTP 200 observed live on 2026-11-25, but the body was empty ([]), so its shape is unknown",
)
METRICS_ACTIVITY_MAGIC_NUMBER = _ep(
    "metrics_activity_magic_number",
    "/api/v1/metrics/activity_magic_number",
    "metrics",
    WeeklyMetric,
    returns="list",
    query=("activity_id", "weeks"),
    status="verified",
    verified_on=VERIFIED_ON,
    note="observed live on 2026-11-25; 2-item sample, field meanings inferred from their names",
)
GOALS_LIST = _ep(
    "goals_list", "/api/v1/goals", "goals", GoalSummary, returns="list", verified_on=WRITES_VERIFIED_ON
)
GOAL_GET = _ep("goal_get", "/api/v1/goals/{id}", "goals", Goal, verified_on=WRITES_VERIFIED_ON)
EVENTS_LIST: Endpoint[Any] = _ep(
    "events_list",
    "/api/v1/events",
    "schedules",
    returns="json",
    status="experimental",
    note="HTTP 200 on 2026-12-17, only an empty list seen; items likely look like POST /api/v1/events",
)
NOTES_LIST: Endpoint[Any] = _ep(
    "notes_list",
    "/api/v1/notes",
    "schedules",
    returns="json",
    status="experimental",
    note="HTTP 200 on 2026-12-17, only an empty list seen; notes are written via /api/v1/scheduled_notes",
)
MILESTONES_LIST: Endpoint[Any] = _ep(
    "milestones_list",
    "/api/v1/milestones",
    "goals",
    returns="json",
    status="experimental",
    note="HTTP 200 on 2026-12-17 but only an empty list was seen",
)
WIDGETS_LIST: Endpoint[Any] = _ep(
    "widgets_list",
    "/api/v1/widgets",
    "activities",
    returns="json",
    status="experimental",
    note="logbook/slider widget templates (ids needed to attach a logbook to a workout)",
)
BIOMETRIC_ATTRIBUTES_LIST: Endpoint[Any] = _ep(
    "biometric_attributes_list",
    "/api/v1/biometric_attributes",
    "metrics",
    returns="json",
    verified_on=WRITES_VERIFIED_ON,
    note="the daily metrics you set up (weight, sleep...): id, name, units, style, options",
)
BIOMETRICS_DAY: Endpoint[Any] = _ep(
    "biometrics_day",
    "/api/v1/biometrics/day",
    "metrics",
    returns="json",
    query=("date",),
    verified_on=WRITES_VERIFIED_ON,
    note="one planner day: every daily metric with its records (biometric_record_id, value, notes)",
)

# --- writes (each one was sent live on a throwaway object and cleaned up afterwards) ----------------
ACTIVITY_CREATE = _w(
    "activity_create",
    "POST",
    "/api/v1/activities",
    "activities",
    Activity,
    note="body {activity: {name, description, category_id, details, duration (ms), outdoor, "
    "exercises: [{exercise_library_item_id, position, rest_seconds, sets: [...]}], widgets}}",
)
ACTIVITY_UPDATE: Endpoint[Any] = _w(
    "activity_update",
    "PATCH",
    "/api/v1/activities/{id}",
    "activities",
    note="metadata only: sending `exercises` here answers 500; edit exercises and sets with "
    "their own endpoints. The answer is a partial object",
)
ACTIVITY_DELETE = _del("activity_delete", "/api/v1/activities/{id}", "activities")
ACTIVITY_EXERCISE_CREATE: Endpoint[Any] = _w(
    "activity_exercise_create", "POST", "/api/v1/activity_exercises", "activities"
)
ACTIVITY_EXERCISE_UPDATE: Endpoint[Any] = _w(
    "activity_exercise_update",
    "PATCH",
    "/api/v1/activity_exercises/{id}",
    "activities",
    note="positions are not shifted by the server: renumber the others yourself",
)
ACTIVITY_EXERCISE_DELETE = _del("activity_exercise_delete", "/api/v1/activity_exercises/{id}", "activities")
ACTIVITY_SET_CREATE: Endpoint[Any] = _w(
    "activity_set_create", "POST", "/api/v1/activity_exercise_sets", "activities"
)
ACTIVITY_SET_UPDATE: Endpoint[Any] = _w(
    "activity_set_update", "PATCH", "/api/v1/activity_exercise_sets/{id}", "activities"
)
ACTIVITY_SET_DELETE = _del("activity_set_delete", "/api/v1/activity_exercise_sets/{id}", "activities")
SCHEDULE_CREATE: Endpoint[Any] = _w(
    "schedule_create", "POST", "/api/v1/scheduled_activities/new_calendar", "schedules"
)
SCHEDULE_UPDATE: Endpoint[Any] = _w(
    "schedule_update",
    "PATCH",
    "/api/v1/scheduled_activities/{id}",
    "schedules",
    note="answers 204 with no body",
)
SCHEDULE_DELETE = _del("schedule_delete", "/api/v1/scheduled_activities/{id}", "schedules")
EXERCISE_CREATE: Endpoint[Any] = _w("exercise_create", "POST", "/api/v1/exercise_library_items", "exercises")
EXERCISE_UPDATE: Endpoint[Any] = _w(
    "exercise_update", "PATCH", "/api/v1/exercise_library_items/{id}", "exercises"
)
EXERCISE_DELETE = _del("exercise_delete", "/api/v1/exercise_library_items/{id}", "exercises")
TEST_TEMPLATE_CREATE: Endpoint[Any] = _w(
    "test_template_create", "POST", "/api/v1/custom_test_templates", "tests"
)
TEST_TEMPLATE_UPDATE: Endpoint[Any] = _w(
    "test_template_update",
    "PATCH",
    "/api/v1/custom_test_templates/{id}",
    "tests",
    note="field type and unit lock after the first result (UI rule; not checked here)",
)
TEST_TEMPLATE_DELETE = _del("test_template_delete", "/api/v1/custom_test_templates/{id}", "tests")
TEST_RESULT_CREATE: Endpoint[Any] = _w(
    "test_result_create",
    "POST",
    "/api/v1/custom_test_results",
    "tests",
    note="also creates a scheduled test entry for that day (scheduled_custom_test_id in the answer)",
)
TEST_RESULT_UPDATE: Endpoint[Any] = _w(
    "test_result_update", "PATCH", "/api/v1/custom_test_results/{id}", "tests"
)
TEST_RESULT_DELETE = _del(
    "test_result_delete",
    "/api/v1/custom_test_results/{id}",
    "tests",
    note="the scheduled test entry the result created stays: delete it separately",
)
TEST_SCHEDULE_CREATE: Endpoint[Any] = _w(
    "test_schedule_create", "POST", "/api/v1/scheduled_custom_tests", "tests"
)
TEST_SCHEDULE_DELETE = _del("test_schedule_delete", "/api/v1/scheduled_custom_tests/{id}", "tests")
SCHEDULE_BULK: Endpoint[Any] = _w(
    "schedule_bulk",
    "POST",
    "/api/v1/scheduled_activities/new_calendar_bulk",
    "schedules",
    note="answers {data: [dates]} only, without the ids of the new planner items: read the planner to "
    "get them. num_times counts workouts; the web app's default is 10 and nothing caps it",
)
NOTE_CREATE: Endpoint[Any] = _w(
    "note_create",
    "POST",
    "/api/v1/scheduled_notes",
    "schedules",
    note="style: note, milestone or rest (events and phases use other endpoints); others answer 422",
)
NOTE_UPDATE: Endpoint[Any] = _w("note_update", "PATCH", "/api/v1/scheduled_notes/{id}", "schedules")
NOTE_DELETE = _del("note_delete", "/api/v1/scheduled_notes/{id}", "schedules")
EVENT_CREATE: Endpoint[Any] = _w(
    "event_create",
    "POST",
    "/api/v1/events",
    "schedules",
    note="event_type seen: competition; countdown_type seen: daily",
)
EVENT_UPDATE: Endpoint[Any] = _w("event_update", "PATCH", "/api/v1/events/{id}", "schedules")
EVENT_DELETE = _del("event_delete", "/api/v1/events/{id}", "schedules")
GOAL_CREATE = _w(
    "goal_create",
    "POST",
    "/api/v1/goals",
    "goals",
    Goal,
    note="title, details, style and status are required (422 otherwise); status: in_progress or complete",
)
GOAL_UPDATE: Endpoint[Any] = _w(
    "goal_update", "PATCH", "/api/v1/goals/{id}", "goals", note="an unknown status answers 500, not 422"
)
GOAL_DELETE = _del("goal_delete", "/api/v1/goals/{id}", "goals")
COLOR_BLOCK_CREATE: Endpoint[Any] = _w(
    "color_block_create",
    "POST",
    "/api/v1/schedule_color_blocks",
    "schedules",
    note="a planner phase; body NOT wrapped in a root key: {start_date, end_date, colour (#rrggbb), label}. "
    "The planner days list it under color_blocks with a different id than the one returned here",
)
COLOR_BLOCK_UPDATE: Endpoint[Any] = _w(
    "color_block_update", "PATCH", "/api/v1/schedule_color_blocks/{id}", "schedules", note="unwrapped body"
)
COLOR_BLOCK_DELETE = _del("color_block_delete", "/api/v1/schedule_color_blocks/{id}", "schedules")
BIOMETRIC_ATTRIBUTE_CREATE: Endpoint[Any] = _w(
    "biometric_attribute_create",
    "POST",
    "/api/v1/biometric_attributes",
    "metrics",
    note="unwrapped body {name, units, description}",
)
BIOMETRIC_ATTRIBUTE_UPDATE: Endpoint[Any] = _w(
    "biometric_attribute_update",
    "PATCH",
    "/api/v1/biometric_attributes/{id}",
    "metrics",
    note="unwrapped body",
)
BIOMETRIC_ATTRIBUTE_DELETE = _del(
    "biometric_attribute_delete", "/api/v1/biometric_attributes/{id}", "metrics"
)
BIOMETRIC_RECORDS_SET: Endpoint[Any] = _w(
    "biometric_records_set",
    "PATCH",
    "/api/v1/biometric_records/many",
    "metrics",
    note="body {date, records: [{biometric_attribute_id, value}]}; answers 204; sets the value for that day",
)
BIOMETRIC_RECORD_DELETE = _del("biometric_record_delete", "/api/v1/biometric_records/{id}", "metrics")

ENDPOINTS: tuple[Endpoint[Any], ...] = (
    SIGNIN,
    ACCOUNT_STATUS,
    ACCOUNT_PREFERENCES,
    ACCOUNT_SETTINGS,
    EXPERIMENTAL_FEATURES,
    STRAVA_STATUS,
    THE_CRAG_STATUS,
    COACHING_CONVERSATIONS,
    ACTIVITIES_LIST,
    ACTIVITY_GET,
    CATEGORIES_LIST,
    EXERCISES_LIST,
    SCHEDULES_USER_MONTH,
    TESTS_LIST,
    TEST_PROGRESS,
    DASHBOARD,
    METRICS_ACTIVITY_ALL_TIME,
    METRICS_ACTIVITY_LIST,
    METRICS_ACTIVITY_MAGIC_NUMBER,
    ACTIVITY_CREATE,
    ACTIVITY_UPDATE,
    ACTIVITY_DELETE,
    ACTIVITY_EXERCISE_CREATE,
    ACTIVITY_EXERCISE_UPDATE,
    ACTIVITY_EXERCISE_DELETE,
    ACTIVITY_SET_CREATE,
    ACTIVITY_SET_UPDATE,
    ACTIVITY_SET_DELETE,
    SCHEDULE_CREATE,
    SCHEDULE_UPDATE,
    SCHEDULE_DELETE,
    EXERCISE_CREATE,
    EXERCISE_UPDATE,
    EXERCISE_DELETE,
    TEST_TEMPLATE_CREATE,
    TEST_TEMPLATE_UPDATE,
    TEST_TEMPLATE_DELETE,
    TEST_RESULT_CREATE,
    TEST_RESULT_UPDATE,
    TEST_RESULT_DELETE,
    TEST_SCHEDULE_CREATE,
    TEST_SCHEDULE_DELETE,
    SCHEDULE_BULK,
    NOTE_CREATE,
    NOTE_UPDATE,
    NOTE_DELETE,
    EVENT_CREATE,
    EVENT_UPDATE,
    EVENT_DELETE,
    GOALS_LIST,
    GOAL_GET,
    EVENTS_LIST,
    NOTES_LIST,
    MILESTONES_LIST,
    WIDGETS_LIST,
    GOAL_CREATE,
    GOAL_UPDATE,
    GOAL_DELETE,
    BIOMETRIC_ATTRIBUTES_LIST,
    BIOMETRICS_DAY,
    COLOR_BLOCK_CREATE,
    COLOR_BLOCK_UPDATE,
    COLOR_BLOCK_DELETE,
    BIOMETRIC_ATTRIBUTE_CREATE,
    BIOMETRIC_ATTRIBUTE_UPDATE,
    BIOMETRIC_ATTRIBUTE_DELETE,
    BIOMETRIC_RECORDS_SET,
    BIOMETRIC_RECORD_DELETE,
)
