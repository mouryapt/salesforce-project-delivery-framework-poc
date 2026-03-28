"""
Salesforce Project Delivery Framework — backlog management with MoSCoW
prioritisation, sprint planning, release tracking, and velocity reporting.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Priority(Enum):
    MUST_HAVE = "Must Have"
    SHOULD_HAVE = "Should Have"
    COULD_HAVE = "Could Have"
    WONT_HAVE = "Won't Have"


class BacklogItemStatus(Enum):
    BACKLOG = "Backlog"
    IN_PROGRESS = "In Progress"
    IN_REVIEW = "In Review"
    DONE = "Done"
    BLOCKED = "Blocked"


class SprintStatus(Enum):
    PLANNED = "Planned"
    ACTIVE = "Active"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


class Cloud(Enum):
    SALES_CLOUD = "Sales Cloud"
    SERVICE_CLOUD = "Service Cloud"
    MARKETING_CLOUD = "Marketing Cloud"
    PLATFORM = "Platform"
    INTEGRATION = "Integration"


@dataclass
class BacklogItem:
    item_id: str
    title: str
    priority: Priority
    cloud: Cloud
    story_points: int
    status: BacklogItemStatus = BacklogItemStatus.BACKLOG
    assignee: str = ""
    sprint_id: str = ""
    acceptance_criteria: list[str] = field(default_factory=list)
    blocked_reason: str = ""

    @property
    def is_done(self) -> bool:
        return self.status == BacklogItemStatus.DONE

    @property
    def is_blocked(self) -> bool:
        return self.status == BacklogItemStatus.BLOCKED

    @property
    def is_must_have(self) -> bool:
        return self.priority == Priority.MUST_HAVE

    def block(self, reason: str) -> None:
        self.status = BacklogItemStatus.BLOCKED
        self.blocked_reason = reason

    def unblock(self) -> None:
        if self.status == BacklogItemStatus.BLOCKED:
            self.status = BacklogItemStatus.IN_PROGRESS
            self.blocked_reason = ""


@dataclass
class Sprint:
    sprint_id: str
    name: str
    start_date: str
    end_date: str
    status: SprintStatus = SprintStatus.PLANNED
    items: list[str] = field(default_factory=list)  # backlog item IDs
    capacity_points: int = 40

    def add_item(self, item_id: str) -> None:
        if item_id not in self.items:
            self.items.append(item_id)

    def remove_item(self, item_id: str) -> bool:
        if item_id in self.items:
            self.items.remove(item_id)
            return True
        return False

    def start(self) -> bool:
        if self.status == SprintStatus.PLANNED:
            self.status = SprintStatus.ACTIVE
            return True
        return False

    def complete(self) -> bool:
        if self.status == SprintStatus.ACTIVE:
            self.status = SprintStatus.COMPLETED
            return True
        return False

    @property
    def is_active(self) -> bool:
        return self.status == SprintStatus.ACTIVE


@dataclass
class Release:
    release_id: str
    name: str
    target_date: str
    sprints: list[str] = field(default_factory=list)  # sprint IDs
    status: str = "Planned"
    go_live_confirmed: bool = False

    def add_sprint(self, sprint_id: str) -> None:
        if sprint_id not in self.sprints:
            self.sprints.append(sprint_id)


class ProjectTracker:
    """
    Salesforce programme backlog, sprint, and release tracker with MoSCoW
    prioritisation and velocity reporting.
    """

    def __init__(self, project_name: str) -> None:
        self.project_name = project_name
        self._backlog: dict[str, BacklogItem] = {}
        self._sprints: dict[str, Sprint] = {}
        self._releases: dict[str, Release] = {}

    # ------------------------------------------------------------------
    # Backlog management
    # ------------------------------------------------------------------

    def add_item(self, item: BacklogItem) -> None:
        self._backlog[item.item_id] = item

    def get_item(self, item_id: str) -> BacklogItem | None:
        return self._backlog.get(item_id)

    def get_items_by_priority(self, priority: Priority) -> list[BacklogItem]:
        return [i for i in self._backlog.values() if i.priority == priority]

    def get_items_by_cloud(self, cloud: Cloud) -> list[BacklogItem]:
        return [i for i in self._backlog.values() if i.cloud == cloud]

    def get_blocked_items(self) -> list[BacklogItem]:
        return [i for i in self._backlog.values() if i.is_blocked]

    def assign_to_sprint(self, item_id: str, sprint_id: str) -> bool:
        item = self._backlog.get(item_id)
        sprint = self._sprints.get(sprint_id)
        if not item or not sprint:
            return False
        item.sprint_id = sprint_id
        sprint.add_item(item_id)
        return True

    def complete_item(self, item_id: str) -> bool:
        item = self._backlog.get(item_id)
        if not item:
            return False
        item.status = BacklogItemStatus.DONE
        return True

    # ------------------------------------------------------------------
    # Sprint management
    # ------------------------------------------------------------------

    def add_sprint(self, sprint: Sprint) -> None:
        self._sprints[sprint.sprint_id] = sprint

    def get_sprint(self, sprint_id: str) -> Sprint | None:
        return self._sprints.get(sprint_id)

    def get_active_sprint(self) -> Sprint | None:
        for sprint in self._sprints.values():
            if sprint.is_active:
                return sprint
        return None

    def calculate_sprint_velocity(self, sprint_id: str) -> int:
        """Sum of story points for DONE items in this sprint."""
        sprint = self._sprints.get(sprint_id)
        if not sprint:
            return 0
        total = 0
        for item_id in sprint.items:
            item = self._backlog.get(item_id)
            if item and item.is_done:
                total += item.story_points
        return total

    def calculate_sprint_completion_pct(self, sprint_id: str) -> float:
        sprint = self._sprints.get(sprint_id)
        if not sprint or not sprint.items:
            return 0.0
        done = sum(
            1 for iid in sprint.items
            if (item := self._backlog.get(iid)) and item.is_done
        )
        return (done / len(sprint.items)) * 100

    # ------------------------------------------------------------------
    # Release management
    # ------------------------------------------------------------------

    def add_release(self, release: Release) -> None:
        self._releases[release.release_id] = release

    def get_release(self, release_id: str) -> Release | None:
        return self._releases.get(release_id)

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def get_backlog_summary(self) -> dict[str, Any]:
        total = len(self._backlog)
        by_priority = {p.value: 0 for p in Priority}
        by_status = {s.value: 0 for s in BacklogItemStatus}
        total_points = 0
        done_points = 0

        for item in self._backlog.values():
            by_priority[item.priority.value] += 1
            by_status[item.status.value] += 1
            total_points += item.story_points
            if item.is_done:
                done_points += item.story_points

        return {
            "total_items": total,
            "by_priority": by_priority,
            "by_status": by_status,
            "total_story_points": total_points,
            "done_story_points": done_points,
            "blocked_items": len(self.get_blocked_items()),
        }

    def get_must_have_completion_pct(self) -> float:
        must_haves = self.get_items_by_priority(Priority.MUST_HAVE)
        if not must_haves:
            return 0.0
        done = sum(1 for i in must_haves if i.is_done)
        return (done / len(must_haves)) * 100
