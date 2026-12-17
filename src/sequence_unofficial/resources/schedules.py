from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .. import endpoints as ep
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
