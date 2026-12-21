"""Threshold alert rules over analysis metrics."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AlertRule:
    metric: str
    operator: str  # one of >, >=, <, <=, ==
    threshold: float
    severity: str = "warning"
    message: str = ""

    def __post_init__(self) -> None:
        if self.operator not in (">", ">=", "<", "<=", "=="):
            raise ValueError(f"unsupported operator: {self.operator}")
        if self.severity not in ("info", "warning", "critical"):
            raise ValueError(f"unsupported severity: {self.severity}")
        if not self.metric.strip():
            raise ValueError("metric must be non-empty")

    def evaluate(self, metrics: dict[str, Any]) -> dict[str, Any] | None:
        if self.metric not in metrics:
            return None
        value = float(metrics[self.metric])
        fired = {
            ">": value > self.threshold, ">=": value >= self.threshold,
            "<": value < self.threshold, "<=": value <= self.threshold,
            "==": value == self.threshold,
        }[self.operator]
        if not fired:
            return None
        return {
            "metric": self.metric, "value": value, "operator": self.operator,
            "threshold": self.threshold, "severity": self.severity,
            "message": self.message or
                       f"{self.metric}={value:.4f} {self.operator} {self.threshold}",
        }


def evaluate_rules(rules: list[AlertRule], metrics: dict[str, Any]) -> list[dict[str, Any]]:
    return [alert for rule in rules if (alert := rule.evaluate(metrics)) is not None]


def default_rules() -> list[AlertRule]:
    return [
        AlertRule("cloud_percent", ">", 40.0, "warning", "High cloud cover"),
        AlertRule("ndvi_mean", "<", 0.15, "warning", "Low vegetation signal"),
        AlertRule("water_fraction", ">", 0.5, "info", "Scene is mostly water"),
        AlertRule("changed_fraction", ">", 0.3, "critical", "Large change detected"),
    ]
