from __future__ import annotations

from typing import Any

from .. import endpoints as ep
from ..models import ExerciseLibraryItem
from ._base import Resource


class Exercises(Resource):
    """The exercise library (built-in and custom exercises)."""

    def list(self, *, custom: bool | None = None, search: str | None = None) -> list[ExerciseLibraryItem]:
        """Experimental endpoint. ``custom`` and ``search`` are filtered client-side (no server
        parameters are known); ``search`` matches the name case-insensitively."""
        items = self._c.fetch_list(ep.EXERCISES_LIST)
        if custom is not None:
            items = [i for i in items if bool(i.custom) == custom]
        if search:
            needle = search.casefold()
            items = [i for i in items if needle in (i.name or "").casefold()]
        return items

    # --- writes ---------------------------------------------------------------------------------
    def create(self, name: str, category: str, *, description: str = "", unilateral: bool = False) -> Any:
        """Create a custom exercise. ``category`` is the data kind and cannot be changed later:
        ``reps_only``, ``duration``, ``duration_weight`` (others exist in the app; see the library list)."""
        body = {
            "exercise_library_item": {
                "name": name,
                "description": description,
                "category": category,
                "unilateral": unilateral,
            }
        }
        return self._c.request(ep.EXERCISE_CREATE, body=body)

    def update(self, exercise_id: str, **fields: Any) -> Any:
        return self._c.request(
            ep.EXERCISE_UPDATE, path_params={"id": exercise_id}, body={"exercise_library_item": fields}
        )

    def delete(self, exercise_id: str, *, confirm: str | None = None) -> Any:
        """Delete a custom exercise (it disappears from the library list)."""

        def snapshot() -> Any:
            return next((i.raw for i in self.list() if i.id == exercise_id), {"id": exercise_id})

        return self._c.request(
            ep.EXERCISE_DELETE, path_params={"id": exercise_id}, confirm=confirm, backup=snapshot
        )
