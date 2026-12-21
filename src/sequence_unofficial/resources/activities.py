from __future__ import annotations

from typing import Any

from .. import endpoints as ep
from ..models import Activity, Category
from ._base import Resource


class Activities(Resource):
    """Workouts (called "activities" by the API) with their exercises and sets.

    Writes need ``Sequence(allow_writes=True)``. The web app keeps exercises and sets as separate
    objects: ``update`` changes the workout's metadata only; use the exercise/set methods for the rest.
    Deletes are destructive: they need ``confirm=<the id>`` and save a copy to the backup directory first.
    """

    def list(self, *, skip_widgets: bool = True) -> list[Activity]:
        """All workouts. Experimental: the list body was never captured; items may be partial."""
        return self._c.fetch_list(ep.ACTIVITIES_LIST, params={"skip_widgets": 1 if skip_widgets else None})

    def get(self, activity_id: str) -> Activity:
        """One workout with its exercises and sets."""
        return self._c.fetch(ep.ACTIVITY_GET, path_params={"id": activity_id})

    def categories(self) -> list[Category]:
        return self._c.fetch_list(ep.CATEGORIES_LIST)

    # --- writes ---------------------------------------------------------------------------------
    def create(
        self,
        name: str,
        description: str,
        category_id: str,
        *,
        duration_minutes: int = 0,
        details: str | None = None,
        outdoor: bool = False,
        exercises: list[dict[str, Any]] | None = None,
        widgets: list[dict[str, Any]] | None = None,
        dry_run: bool = False,
    ) -> Activity:
        """Create a workout. ``name`` <= 30 chars, ``description`` <= 200 (the web app's limits).

        ``exercises`` items: ``{"exercise_library_item_id", "position", "rest_seconds", "sets": [{"position",
        "weight", "reps", "duration_seconds", "rest_seconds", "kind": "normal"}]}``.
        """
        body = {
            "activity": {
                "name": name,
                "description": description,
                "category_id": category_id,
                "details": details or "",
                "duration": int(duration_minutes * 60_000),
                "outdoor": outdoor,
                "exercises": exercises or [],
                "widgets": widgets or [],
            }
        }
        return self._c.request(ep.ACTIVITY_CREATE, body=body, dry_run=dry_run)

    def update(self, activity_id: str, *, dry_run: bool = False, **fields: Any) -> Any:
        """Change metadata: ``name``, ``description``, ``category_id``, ``details``, ``duration`` (ms),
        ``outdoor``. Send the fields you want to change; ``exercises`` is not accepted here."""
        if "exercises" in fields:
            raise ValueError("update() takes metadata only; use add_exercise / update_exercise / add_set")
        return self._c.request(
            ep.ACTIVITY_UPDATE, path_params={"id": activity_id}, body={"activity": fields}, dry_run=dry_run
        )

    def delete(self, activity_id: str, *, confirm: str | None = None) -> None:
        """Delete a workout (scheduled copies in the planner go with it, per the web app)."""
        self._c.request(
            ep.ACTIVITY_DELETE,
            path_params={"id": activity_id},
            confirm=confirm,
            backup=lambda: self.get(activity_id).raw,
        )

    def add_exercise(
        self, activity_id: str, exercise_library_item_id: str, position: int, **fields: Any
    ) -> Any:
        """Add a library exercise to a workout (it starts with no sets); extra ``fields``: ``rest_seconds``,
        ``notes``, ``rounds``..."""
        body = {
            "activity_exercise": {
                "activity_id": activity_id,
                "exercise_library_item_id": exercise_library_item_id,
                "position": position,
                **fields,
            }
        }
        return self._c.request(ep.ACTIVITY_EXERCISE_CREATE, body=body)

    def update_exercise(self, exercise_id: str, **fields: Any) -> Any:
        """``rest_seconds``, ``notes``, ``position`` ... The server does not renumber the other exercises."""
        return self._c.request(
            ep.ACTIVITY_EXERCISE_UPDATE, path_params={"id": exercise_id}, body={"activity_exercise": fields}
        )

    def delete_exercise(self, activity_id: str, exercise_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.ACTIVITY_EXERCISE_DELETE,
            path_params={"id": exercise_id},
            confirm=confirm,
            backup=lambda: self.get(activity_id).raw,
        )

    def add_set(self, exercise_id: str, position: int, **fields: Any) -> Any:
        """Add a set: ``weight``, ``reps``, ``duration_seconds``, ``distance_meters``, ``rest_seconds``,
        ``kind`` (``normal``)... Which of them matter depends on the exercise's category.
        For a unilateral exercise ``left_weight``, ``left_reps``, ``left_duration_seconds`` give the
        left side its own values (the others apply to the right)."""
        fields.setdefault("kind", "normal")
        body = {
            "activity_exercise_set": {"activity_exercise_id": exercise_id, "position": position, **fields}
        }
        return self._c.request(ep.ACTIVITY_SET_CREATE, body=body)

    def set_unilateral(
        self, exercise_id: str, unilateral: bool = True, *, side_rest_seconds: int | None = None
    ) -> Any:
        """Turn the one-side-at-a-time mode on or off for an exercise inside one workout.
        Set values are then per side; use ``update_set(..., left_weight=..)`` for a different left side."""
        fields: dict[str, Any] = {"unilateral": unilateral}
        if side_rest_seconds is not None:
            fields["side_rest_seconds"] = side_rest_seconds
        return self.update_exercise(exercise_id, **fields)

    def update_set(self, set_id: str, **fields: Any) -> Any:
        return self._c.request(
            ep.ACTIVITY_SET_UPDATE, path_params={"id": set_id}, body={"activity_exercise_set": fields}
        )

    def delete_set(self, activity_id: str, set_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.ACTIVITY_SET_DELETE,
            path_params={"id": set_id},
            confirm=confirm,
            backup=lambda: self.get(activity_id).raw,
        )
