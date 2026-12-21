"""Write endpoints: each sample request/response through the real client path, plus backup-before-delete."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from sequence_unofficial import BackupFailed, ConfirmationRequired, Sequence, WritesDisabled
from sequence_unofficial.endpoints import ENDPOINTS, Endpoint

from .conftest import FAKE_CSRF, all_fixtures, sent, signin_response

WRITES = {f"{e.method} {e.path}": e for e in ENDPOINTS if e.is_write}
FIXTURES = [f for f in all_fixtures() if f"{f['method']} {f['path']}" in WRITES]


def test_every_write_endpoint_has_a_sample() -> None:
    assert {f"{f['method']} {f['path']}" for f in FIXTURES} == set(WRITES)


@pytest.mark.parametrize("fx", FIXTURES, ids=lambda f: f"{f['method']} {f['path']}")
def test_write_sends_csrf_and_returns_the_sample_answer(
    fx: dict[str, Any], mock: respx.MockRouter, make_client: Any, allow_unbacked_destructive: None
) -> None:
    ep: Endpoint[Any] = WRITES[f"{fx['method']} {fx['path']}"]
    mock.post("/signin").mock(return_value=signin_response())
    path = ep.path.replace("{id}", "1111")
    status = fx["status"]
    route = mock.route(method=ep.method, path=path).mock(
        return_value=httpx.Response(status, json=fx["response"])
        if fx["response"] is not None
        else httpx.Response(status)
    )
    client: Sequence = make_client(allow_writes=True)
    kwargs: dict[str, Any] = {"body": fx["request"]}
    if "{id}" in ep.path:
        kwargs["path_params"] = {"id": "1111"}
    if ep.destructive:
        kwargs["confirm"] = "1111"
    result = client.request(ep, **kwargs)
    request = sent(route)[0]
    assert request.headers["x-csrf-token"] == FAKE_CSRF
    if fx["request"] is not None:
        assert json.loads(request.content) == fx["request"]
    if fx["response"] is None:
        assert result is None
    elif ep.returns == "one":
        assert result.raw == fx["response"]
    else:
        assert result == fx["response"]


def test_delete_workout_writes_a_backup_first(
    mock: respx.MockRouter, make_client: Any, tmp_path: Path
) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    get = mock.get("/api/v1/activities/abc").mock(
        return_value=httpx.Response(200, json={"id": "abc", "activity_name": "Heavy day"})
    )
    delete = mock.delete("/api/v1/activities/abc").mock(return_value=httpx.Response(204))
    client: Sequence = make_client(allow_writes=True, backup_dir=tmp_path / "bk")
    client.activities.delete("abc", confirm="abc")
    assert get.called and delete.called
    files = list((tmp_path / "bk").glob("*activity_delete-abc.json"))
    assert len(files) == 1
    saved = json.loads(files[0].read_text(encoding="utf-8"))
    assert saved["data"]["activity_name"] == "Heavy day"
    assert files[0].stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "bk").stat().st_mode & 0o777 == 0o700


def test_delete_needs_the_matching_confirm_and_sends_nothing_without_it(
    mock: respx.MockRouter, make_client: Any, tmp_path: Path
) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    delete = mock.delete("/api/v1/activities/abc").mock(return_value=httpx.Response(204))
    client: Sequence = make_client(allow_writes=True, backup_dir=tmp_path / "bk")
    with pytest.raises(ConfirmationRequired):
        client.activities.delete("abc")
    with pytest.raises(ConfirmationRequired):
        client.activities.delete("abc", confirm="other")
    assert not delete.called
    assert not (tmp_path / "bk").exists()


def test_a_failed_backup_stops_the_delete(mock: respx.MockRouter, make_client: Any, tmp_path: Path) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    mock.get("/api/v1/activities/abc").mock(return_value=httpx.Response(404))
    delete = mock.delete("/api/v1/activities/abc").mock(return_value=httpx.Response(204))
    client: Sequence = make_client(allow_writes=True, backup_dir=tmp_path / "bk")
    with pytest.raises(BackupFailed):
        client.activities.delete("abc", confirm="abc")
    assert not delete.called


def test_writes_are_still_off_by_default(mock: respx.MockRouter, make_client: Any) -> None:
    route = mock.post("/api/v1/activities").mock(return_value=httpx.Response(201, json={}))
    client: Sequence = make_client()
    with pytest.raises(WritesDisabled):
        client.activities.create("x", "y", "cat")
    assert not route.called


def test_update_refuses_exercises_in_the_body(make_client: Any) -> None:
    client: Sequence = make_client(allow_writes=True)
    with pytest.raises(ValueError, match="metadata only"):
        client.activities.update("abc", exercises=[])


def test_resource_helpers_build_the_captured_bodies(mock: respx.MockRouter, make_client: Any) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    client: Sequence = make_client(allow_writes=True)
    r1 = mock.post("/api/v1/scheduled_activities/new_calendar").mock(
        return_value=httpx.Response(201, json={"id": "s"})
    )
    r2 = mock.post("/api/v1/custom_test_results").mock(return_value=httpx.Response(201, json={"id": "r"}))
    r3 = mock.post("/api/v1/activity_exercise_sets").mock(return_value=httpx.Response(201, json={"id": "x"}))
    client.schedules.schedule("act", date(2026, 12, 30))
    client.tests.add_result("tpl", date(2026, 12, 17), {"f1": 42})
    client.activities.add_set("ex", 2, duration_seconds=10, weight=5)
    assert json.loads(sent(r1)[0].content) == {"activity_id": "act", "date": "2026-12-30"}
    assert json.loads(sent(r2)[0].content) == {
        "custom_test_result": {
            "custom_test_template_id": "tpl",
            "test_date": "2026-12-17",
            "values": {"f1": 42},
        }
    }
    assert json.loads(sent(r3)[0].content) == {
        "activity_exercise_set": {
            "activity_exercise_id": "ex",
            "position": 2,
            "duration_seconds": 10,
            "weight": 5,
            "kind": "normal",
        }
    }


def test_bulk_schedule_validates_and_returns_dates(mock: respx.MockRouter, make_client: Any) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    route = mock.post("/api/v1/scheduled_activities/new_calendar_bulk").mock(
        return_value=httpx.Response(201, json={"data": ["2026-12-31", "2027-01-07"]})
    )
    client: Sequence = make_client(allow_writes=True)
    from sequence_unofficial import InvalidArgument

    with pytest.raises(InvalidArgument):
        client.schedules.bulk_schedule(
            "a", date(2026, 12, 31), ["thursday"]
        )  # neither num_times nor end_date
    with pytest.raises(InvalidArgument):
        client.schedules.bulk_schedule("a", date(2026, 12, 31), ["thursday"], num_times=103)
    with pytest.raises(InvalidArgument):
        client.schedules.bulk_schedule("a", date(2026, 12, 31), ["thu"], num_times=3)
    assert not route.called
    dates = client.schedules.bulk_schedule("a", date(2026, 12, 31), ["Thursday"], num_times=2)
    assert dates == ["2026-12-31", "2027-01-07"]
    body = json.loads(sent(route)[0].content)
    assert body["thursday"] is True and body["monday"] is False and body["num_times"] == 2
    assert body["end_date"] is None and body["repeat_duration"] == "week"


def test_note_and_event_bodies(mock: respx.MockRouter, make_client: Any) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    n = mock.post("/api/v1/scheduled_notes").mock(return_value=httpx.Response(201, json={"id": "n"}))
    e = mock.post("/api/v1/events").mock(return_value=httpx.Response(201, json={"id": "e"}))
    client: Sequence = make_client(allow_writes=True)
    client.schedules.add_note(date(2026, 12, 31), "t", "<p>d</p>", style="rest")
    client.schedules.add_event(date(2026, 12, 31), "Comp")
    assert json.loads(sent(n)[0].content) == {
        "scheduled_note": {
            "title": "t",
            "style": "rest",
            "scheduled_at": "2026-12-31",
            "description": "<p>d</p>",
        }
    }
    assert json.loads(sent(e)[0].content)["event"]["event_type"] == "competition"


def test_goal_helpers_and_reads(mock: respx.MockRouter, make_client: Any, tmp_path: Path) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    created = mock.post("/api/v1/goals").mock(
        return_value=httpx.Response(201, json={"id": "g1", "title": "Send it"})
    )
    mock.get("/api/v1/goals/g1").mock(return_value=httpx.Response(200, json={"id": "g1", "title": "Send it"}))
    gone = mock.delete("/api/v1/goals/g1").mock(return_value=httpx.Response(204))
    mock.get("/api/v1/goals").mock(
        return_value=httpx.Response(200, json=[{"id": "g1", "title": "Send it", "status": "in_progress"}])
    )
    client: Sequence = make_client(allow_writes=True, backup_dir=tmp_path / "bk")
    assert [g.title for g in client.goals.list()] == ["Send it"]
    goal = client.goals.create("Send it", "<p>x</p>", style="project")
    assert goal.id == "g1"
    assert json.loads(sent(created)[0].content) == {
        "goal": {"title": "Send it", "details": "<p>x</p>", "style": "project", "status": "in_progress"}
    }
    client.goals.delete("g1", confirm="g1")
    assert gone.called and len(list((tmp_path / "bk").glob("*goal_delete-g1.json"))) == 1


def test_daily_metrics_and_phase_bodies(mock: respx.MockRouter, make_client: Any) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    a = mock.post("/api/v1/biometric_attributes").mock(return_value=httpx.Response(201, json={"id": "m"}))
    r = mock.patch("/api/v1/biometric_records/many").mock(return_value=httpx.Response(204))
    p = mock.post("/api/v1/schedule_color_blocks").mock(return_value=httpx.Response(201, json={"id": "p"}))
    client: Sequence = make_client(allow_writes=True)
    client.metrics.create_daily_metric("Weight", "kg")
    client.metrics.log(date(2026, 12, 31), {"m": 72.5})
    client.schedules.add_phase(date(2026, 12, 31), date(2027, 1, 14), "Strength")
    assert json.loads(sent(a)[0].content) == {"name": "Weight", "units": "kg", "description": ""}
    assert json.loads(sent(r)[0].content) == {
        "date": "2026-12-31",
        "records": [{"biometric_attribute_id": "m", "value": "72.5"}],
    }
    assert json.loads(sent(p)[0].content) == {
        "start_date": "2026-12-31",
        "end_date": "2027-01-14",
        "colour": "#673ab7",
        "label": "Strength",
    }


def test_unilateral_helpers_send_the_captured_fields(mock: respx.MockRouter, make_client: Any) -> None:
    mock.post("/signin").mock(return_value=signin_response())
    client: Sequence = make_client(allow_writes=True)
    ex = mock.patch("/api/v1/activity_exercises/e1").mock(return_value=httpx.Response(200, json={"id": "e1"}))
    st = mock.patch("/api/v1/activity_exercise_sets/s1").mock(
        return_value=httpx.Response(200, json={"id": "s1"})
    )
    client.activities.set_unilateral("e1", True, side_rest_seconds=20)
    client.activities.update_set("s1", left_weight=16, left_duration_seconds=8)
    assert json.loads(sent(ex)[0].content) == {
        "activity_exercise": {"unilateral": True, "side_rest_seconds": 20}
    }
    assert json.loads(sent(st)[0].content) == {
        "activity_exercise_set": {"left_weight": 16, "left_duration_seconds": 8}
    }


def test_unilateral_fields_are_parsed() -> None:
    from sequence_unofficial.models import ActivityExercise

    e = ActivityExercise.model_validate(
        {
            "id": "e",
            "unilateral": True,
            "side_rest_seconds": 15,
            "sets": [{"id": "s", "weight": "20.0", "left_weight": "16.0", "left_duration_seconds": 8}],
        }
    )
    assert e.unilateral is True and e.side_rest_seconds == 15
    assert e.sets and e.sets[0].left_weight == 16 and e.sets[0].left_duration_seconds == 8
