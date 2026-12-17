from __future__ import annotations

from datetime import date
from typing import Any

from .. import endpoints as ep
from ..models import WeeklyMetric
from ._base import Resource


class Metrics(Resource):
    """Per-workout metrics. All experimental: shapes are only partly known."""

    def activity_all_time(self, activity_id: str) -> Any:
        return self._c.fetch_json(ep.METRICS_ACTIVITY_ALL_TIME, params={"activity_id": activity_id})

    def activity_list(self, activity_id: str) -> Any:
        return self._c.fetch_json(ep.METRICS_ACTIVITY_LIST, params={"activity_id": activity_id})

    def activity_magic_number(self, activity_id: str, weeks: int = 10) -> list[WeeklyMetric]:
        return self._c.fetch_list(
            ep.METRICS_ACTIVITY_MAGIC_NUMBER, params={"activity_id": activity_id, "weeks": weeks}
        )

    # --- daily metrics (weight, sleep, ...): a metric is an "attribute", a value is a "record" ----------
    def daily_metrics(self) -> Any:
        """The daily metrics you have set up."""
        return self._c.fetch_json(ep.BIOMETRIC_ATTRIBUTES_LIST)

    def day(self, on: date) -> Any:
        """Every daily metric with its recorded values for one day."""
        return self._c.fetch_json(ep.BIOMETRICS_DAY, params={"date": on.isoformat()})

    def create_daily_metric(self, name: str, units: str = "", description: str = "") -> Any:
        return self._c.request(
            ep.BIOMETRIC_ATTRIBUTE_CREATE, body={"name": name, "units": units, "description": description}
        )

    def update_daily_metric(self, metric_id: str, **fields: Any) -> Any:
        return self._c.request(ep.BIOMETRIC_ATTRIBUTE_UPDATE, path_params={"id": metric_id}, body=fields)

    def delete_daily_metric(self, metric_id: str, *, confirm: str | None = None) -> None:
        """Delete a metric and (per the web app) its history; a copy of the metric is saved first."""

        def snapshot() -> Any:
            items = self.daily_metrics()
            return next((i for i in items if i.get("id") == metric_id), {"id": metric_id})

        self._c.request(
            ep.BIOMETRIC_ATTRIBUTE_DELETE, path_params={"id": metric_id}, confirm=confirm, backup=snapshot
        )

    def log(self, on: date, values: dict[str, Any]) -> None:
        """Set the value of daily metrics for a day: ``{metric_id: value}``."""
        records = [{"biometric_attribute_id": k, "value": str(v)} for k, v in values.items()]
        self._c.request(ep.BIOMETRIC_RECORDS_SET, body={"date": on.isoformat(), "records": records})

    def delete_record(self, on: date, record_id: str, *, confirm: str | None = None) -> None:
        self._c.request(
            ep.BIOMETRIC_RECORD_DELETE,
            path_params={"id": record_id},
            confirm=confirm,
            backup=lambda: self.day(on),
        )
