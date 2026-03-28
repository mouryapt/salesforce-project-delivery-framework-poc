"""
RAID Log — Risks, Assumptions, Issues, and Dependencies tracking for
Salesforce programme governance and steering committee reporting.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RAIDType(Enum):
    RISK = "Risk"
    ASSUMPTION = "Assumption"
    ISSUE = "Issue"
    DEPENDENCY = "Dependency"


class Impact(Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Likelihood(Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class RAIDStatus(Enum):
    OPEN = "Open"
    MITIGATED = "Mitigated"
    CLOSED = "Closed"
    ESCALATED = "Escalated"


@dataclass
class RAIDItem:
    item_id: str
    raid_type: RAIDType
    title: str
    description: str
    owner: str
    impact: Impact
    likelihood: Likelihood = Likelihood.MEDIUM
    status: RAIDStatus = RAIDStatus.OPEN
    mitigation: str = ""
    due_date: str = ""
    escalated_to: str = ""

    @property
    def is_open(self) -> bool:
        return self.status == RAIDStatus.OPEN

    @property
    def is_high_impact(self) -> bool:
        return self.impact == Impact.HIGH

    @property
    def risk_score(self) -> int:
        """Simple risk score: Impact × Likelihood (H=3, M=2, L=1)."""
        score_map = {
            Impact.HIGH: 3, Impact.MEDIUM: 2, Impact.LOW: 1
        }
        likelihood_map = {
            Likelihood.HIGH: 3, Likelihood.MEDIUM: 2, Likelihood.LOW: 1
        }
        return score_map[self.impact] * likelihood_map[self.likelihood]

    def escalate(self, escalated_to: str) -> None:
        self.status = RAIDStatus.ESCALATED
        self.escalated_to = escalated_to

    def mitigate(self, mitigation: str) -> None:
        self.mitigation = mitigation
        self.status = RAIDStatus.MITIGATED

    def close(self) -> None:
        self.status = RAIDStatus.CLOSED


class RAIDLog:
    """
    Programme-level RAID Log for Salesforce delivery governance.
    Supports risk scoring, escalation tracking, and steering committee reporting.
    """

    def __init__(self) -> None:
        self._items: dict[str, RAIDItem] = {}

    def add_item(self, item: RAIDItem) -> None:
        self._items[item.item_id] = item

    def get_item(self, item_id: str) -> RAIDItem | None:
        return self._items.get(item_id)

    def get_items_by_type(self, raid_type: RAIDType) -> list[RAIDItem]:
        return [i for i in self._items.values() if i.raid_type == raid_type]

    def get_items_by_status(self, status: RAIDStatus) -> list[RAIDItem]:
        return [i for i in self._items.values() if i.status == status]

    def get_high_impact_items(self) -> list[RAIDItem]:
        return [i for i in self._items.values() if i.is_high_impact and i.is_open]

    def get_escalated_items(self) -> list[RAIDItem]:
        return [i for i in self._items.values()
                if i.status == RAIDStatus.ESCALATED]

    def get_top_risks(self, n: int = 5) -> list[RAIDItem]:
        """Return top N risks sorted by risk score (descending)."""
        risks = [i for i in self._items.values()
                 if i.raid_type == RAIDType.RISK and i.is_open]
        return sorted(risks, key=lambda r: r.risk_score, reverse=True)[:n]

    def get_summary(self) -> dict[str, Any]:
        total = len(self._items)
        by_type = {t.value: 0 for t in RAIDType}
        by_status = {s.value: 0 for s in RAIDStatus}

        for item in self._items.values():
            by_type[item.raid_type.value] += 1
            by_status[item.status.value] += 1

        return {
            "total_items": total,
            "by_type": by_type,
            "by_status": by_status,
            "open_high_impact": len(self.get_high_impact_items()),
            "escalated": len(self.get_escalated_items()),
        }
