from __future__ import annotations

from datetime import date
from typing import Any

from .. import endpoints as ep
from ..models import CustomTestProgress, CustomTestSummary
from ._base import Resource


class Tests(Resource):
    """Custom tests (templates and their results)."""

    def list(self) -> list[CustomTestSummary]:
        return self._c.fetch_list(ep.TESTS_LIST)

    def progress(self, template_id: str) -> CustomTestProgress:
        return self._c.fetch(ep.TEST_PROGRESS, path_params={"id": template_id})

    # --- writes ---------------------------------------------------------------------------------
    def create_template(self, name: str, description: str, fields: list[dict[str, Any]]) -> Any:
        """``fields`` items: ``{"key", "label", "type": "number", "unit", "direction": "higher|lower|neutral",
        "position", "required", "headline", "ordered", "percentage"}``. Keys are yours to choose."""
        body = {"custom_test_template": {"name": name, "description": description, "fields": fields}}
        return self._c.request(ep.TEST_TEMPLATE_CREATE, body=body)

    def update_template(self, template_id: str, **fields: Any) -> Any:
        return self._c.request(
            ep.TEST_TEMPLATE_UPDATE, path_params={"id": template_id}, body={"custom_test_template": fields}
        )

    def delete_template(self, template_id: str, *, confirm: str | None = None) -> None:
        """Delete a test template (its results are lost: they are saved to the backup directory first)."""
        self._c.request(
            ep.TEST_TEMPLATE_DELETE,
            path_params={"id": template_id},
            confirm=confirm,
            backup=lambda: self.progress(template_id).raw,
        )

    def add_result(self, template_id: str, test_date: date, values: dict[str, Any]) -> Any:
        """Record a result: ``values`` maps field key -> number. The server also adds a scheduled test
        entry for that day (``scheduled_custom_test_id`` in the answer)."""
        body = {
            "custom_test_result": {
                "custom_test_template_id": template_id,
                "test_date": test_date.isoformat(),
                "values": values,
            }
        }
        return self._c.request(ep.TEST_RESULT_CREATE, body=body)

    def update_result(self, result_id: str, **fields: Any) -> Any:
        return self._c.request(
            ep.TEST_RESULT_UPDATE, path_params={"id": result_id}, body={"custom_test_result": fields}
        )

    def delete_result(self, template_id: str, result_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.TEST_RESULT_DELETE,
            path_params={"id": result_id},
            confirm=confirm,
            backup=lambda: self.progress(template_id).raw,
        )

    def schedule(self, template_id: str, on: date) -> Any:
        """Put a test on a planner day."""
        return self._c.request(
            ep.TEST_SCHEDULE_CREATE,
            body={"custom_test_template_id": template_id, "scheduled_at": on.isoformat()},
        )

    def unschedule(self, scheduled_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.TEST_SCHEDULE_DELETE,
            path_params={"id": scheduled_id},
            confirm=confirm,
            backup=lambda: {"scheduled_custom_test_id": scheduled_id, "note": "placement only"},
        )
