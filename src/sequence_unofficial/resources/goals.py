from __future__ import annotations

from typing import Any

from .. import endpoints as ep
from ..models import Goal, GoalSummary
from ._base import Resource


class Goals(Resource):
    """Goals (projects, targets) and the planner items the app lists next to them."""

    def list(self) -> list[GoalSummary]:
        return self._c.fetch_list(ep.GOALS_LIST)

    def get(self, goal_id: str) -> Goal:
        return self._c.fetch(ep.GOAL_GET, path_params={"id": goal_id})

    def milestones(self) -> Any:
        """Experimental: only an empty list was ever seen."""
        return self._c.fetch_json(ep.MILESTONES_LIST)

    def widgets(self) -> Any:
        """Experimental: logbook/slider widget templates."""
        return self._c.fetch_json(ep.WIDGETS_LIST)

    # --- writes ---------------------------------------------------------------------------------
    def create(
        self, title: str, details: str, *, style: str = "short_term", status: str = "in_progress"
    ) -> Goal:
        """``details`` is HTML, not blank. ``style``: short_term, medium_term, long_term, project."""
        body = {"goal": {"title": title, "details": details, "style": style, "status": status}}
        return self._c.request(ep.GOAL_CREATE, body=body)

    def update(self, goal_id: str, **fields: Any) -> Any:
        """``title``, ``details``, ``status`` (``in_progress``/``complete``), ``start_date``, ``end_date``."""
        return self._c.request(ep.GOAL_UPDATE, path_params={"id": goal_id}, body={"goal": fields})

    def delete(self, goal_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.GOAL_DELETE,
            path_params={"id": goal_id},
            confirm=confirm,
            backup=lambda: self.get(goal_id).raw,
        )
