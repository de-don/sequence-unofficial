"""Goals: GET /api/v1/goals, GET /api/v1/goals/{id}; widgets: GET /api/v1/widgets."""

from __future__ import annotations

from typing import Any

from .base import SequenceModel


class GoalSummary(SequenceModel):
    id: str
    title: str | None = None
    style: str | None = (
        None  # short_term, long_term, medium_term, project (any text is accepted by the server)
    )
    status: str | None = None  # in_progress or complete (other values answer 500)
    project: bool | None = None


class Goal(SequenceModel):
    id: str
    title: str | None = None
    details: str | None = None
    style: str | None = None
    status: str | None = None
    notes: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    final_date: str | None = None
    scheduled_activities: list[Any] | None = None
    scheduled_notes: list[Any] | None = None
    activities: list[Any] | None = None
    logbook: dict[str, Any] | None = None
    statistics: dict[str, Any] | None = None
    project: bool | None = None
