from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta
from typing import Any, cast

from .. import endpoints as ep
from ..errors import InvalidArgument
from ..models import ScheduleDay
from ._base import Resource


def grid_start(year: int, month: int) -> date:
    """Monday on or before the 1st: where the planner grid for that month starts (inferred)."""
    first = date(year, month, 1)
    return first - timedelta(days=first.weekday())


class Schedules(Resource):
    """The planner."""

    def user_month(self, start_date_of_period: date) -> list[ScheduleDay]:
        """Raw planner call: the days of the grid starting at ``start_date_of_period``."""
        return self._c.fetch_list(
            ep.SCHEDULES_USER_MONTH, params={"start_date_of_period": start_date_of_period.isoformat()}
        )

    def month(self, year: int, month: int) -> list[ScheduleDay]:
        """Planner grid for a month (it may include days of the neighbouring months)."""
        return self.user_month(grid_start(year, month))

    def events(self) -> Any:
        """Experimental: only an empty list was ever seen."""
        return self._c.fetch_json(ep.EVENTS_LIST)

    def notes(self) -> Any:
        """Experimental: only an empty list was ever seen (planner notes are in the planner days)."""
        return self._c.fetch_json(ep.NOTES_LIST)

    # --- writes ---------------------------------------------------------------------------------
    def schedule(self, activity_id: str, on: date) -> Any:
        """Put a workout on a planner day. Returns the scheduled item (its ``id`` is what the others take)."""
        return self._c.request(ep.SCHEDULE_CREATE, body={"activity_id": activity_id, "date": on.isoformat()})

    def update(self, scheduled_id: str, **fields: Any) -> None:
        """Change a scheduled item, e.g. ``notes="..."`` (answers 204)."""
        self._c.request(
            ep.SCHEDULE_UPDATE, path_params={"id": scheduled_id}, body={"scheduled_activity": fields}
        )

    def unschedule(self, scheduled_id: str, *, confirm: str | None = None) -> None:
        """Take a workout off the planner (the workout itself stays)."""
        self._c.request(
            ep.SCHEDULE_DELETE,
            path_params={"id": scheduled_id},
            confirm=confirm,
            backup=lambda: {
                "scheduled_activity_id": scheduled_id,
                "note": "placement only; the workout is kept",
            },
        )

    def bulk_schedule(
        self,
        activity_id: str,
        start: date,
        weekdays: Sequence[str],
        *,
        num_times: int | None = None,
        end_date: date | None = None,
        repeat_every: int = 1,
        allow_many: bool = False,
    ) -> list[str]:
        """Repeat a workout on weekdays (``"monday"``...). Give ``num_times`` (workouts) or ``end_date``.

        Returns the dates the server filled in; the answer has no item ids, read the planner for them.
        More than 60 workouts needs ``allow_many=True``: a typo here once scheduled 103 items, and the Trial
        plan caps scheduled workouts at 50 (the web app does not warn).
        """
        if (num_times is None) == (end_date is None):
            raise InvalidArgument("bulk_schedule: give exactly one of num_times and end_date")
        days = {d.lower() for d in weekdays}
        names = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
        if not days or not days <= set(names):
            raise InvalidArgument(f"bulk_schedule: weekdays must be a non-empty subset of {names}")
        if not allow_many and ((num_times or 0) > 60 or (end_date and (end_date - start).days > 365)):
            raise InvalidArgument(
                "bulk_schedule: more than 60 workouts / a year; pass allow_many=True if intended"
            )
        body: dict[str, Any] = {
            "start_date": start.isoformat(),
            "activity_id": activity_id,
            "repeat_every": repeat_every,
            "repeat_duration": "week",
            **{n: n in days for n in names},
            "back_date_this_week": False,
            "end_date": end_date.isoformat() if end_date else None,
            "num_times": num_times,
            "num_durations": None,
        }
        answer = self._c.request(ep.SCHEDULE_BULK, body=body)
        if not isinstance(answer, dict):
            return []
        data = cast("dict[str, Any]", answer).get("data")
        return [str(d) for d in cast("list[Any]", data)] if isinstance(data, list) else []

    def add_note(self, on: date, title: str, description: str = "", style: str = "note") -> Any:
        """A planner note. ``style``: ``note``, ``milestone`` or ``rest`` (a rest day)."""
        body = {
            "scheduled_note": {
                "title": title,
                "style": style,
                "scheduled_at": on.isoformat(),
                "description": description,
            }
        }
        return self._c.request(ep.NOTE_CREATE, body=body)

    def update_note(self, note_id: str, **fields: Any) -> Any:
        return self._c.request(ep.NOTE_UPDATE, path_params={"id": note_id}, body={"scheduled_note": fields})

    def delete_note(self, note_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.NOTE_DELETE,
            path_params={"id": note_id},
            confirm=confirm,
            backup=lambda: {
                "scheduled_note_id": note_id,
                "note": "content not re-readable by id; see the planner",
            },
        )

    def add_event(
        self,
        on: date,
        name: str,
        *,
        event_type: str = "competition",
        description: str = "",
        countdown_type: str = "daily",
        countup_enabled: bool = False,
    ) -> Any:
        """A countdown event (competition...). The planner shows days until it."""
        body = {
            "event": {
                "name": name,
                "event_date": on.isoformat(),
                "event_type": event_type,
                "description": description,
                "countdown_type": countdown_type,
                "countup_enabled": countup_enabled,
            }
        }
        return self._c.request(ep.EVENT_CREATE, body=body)

    def update_event(self, event_id: str, **fields: Any) -> Any:
        return self._c.request(ep.EVENT_UPDATE, path_params={"id": event_id}, body={"event": fields})

    def delete_event(self, event_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.EVENT_DELETE,
            path_params={"id": event_id},
            confirm=confirm,
            backup=lambda: {"event_id": event_id, "note": "content not re-readable by id; see the planner"},
        )

    def add_phase(self, start: date, end: date, label: str, colour: str = "#673ab7") -> Any:
        """A coloured training phase from ``start`` to ``end`` in the planner (``colour``: ``#rrggbb``)."""
        body = {
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "colour": colour,
            "label": label,
        }
        return self._c.request(ep.COLOR_BLOCK_CREATE, body=body)

    def update_phase(self, phase_id: str, **fields: Any) -> Any:
        """``label``, ``colour``, ``start_date``, ``end_date`` (use the id add_phase returned)."""
        return self._c.request(ep.COLOR_BLOCK_UPDATE, path_params={"id": phase_id}, body=fields)

    def delete_phase(self, phase_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.COLOR_BLOCK_DELETE,
            path_params={"id": phase_id},
            confirm=confirm,
            backup=lambda: {
                "color_block_id": phase_id,
                "note": "content not re-readable by id; see the planner",
            },
        )
