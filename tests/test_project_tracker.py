"""Tests for Salesforce Project Delivery Tracker."""
import pytest
from delivery.project_tracker import (
    BacklogItem,
    BacklogItemStatus,
    Cloud,
    Priority,
    ProjectTracker,
    Release,
    Sprint,
    SprintStatus,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tracker():
    return ProjectTracker("Salesforce CRM Transformation")


@pytest.fixture
def must_have_item():
    return BacklogItem("US-001", "Migrate Account Object", Priority.MUST_HAVE,
                       Cloud.SALES_CLOUD, story_points=8)


@pytest.fixture
def should_have_item():
    return BacklogItem("US-002", "Service Cloud Queue Setup", Priority.SHOULD_HAVE,
                       Cloud.SERVICE_CLOUD, story_points=5)


@pytest.fixture
def could_have_item():
    return BacklogItem("US-003", "Marketing Cloud Campaign", Priority.COULD_HAVE,
                       Cloud.MARKETING_CLOUD, story_points=3)


@pytest.fixture
def sprint1():
    return Sprint("SP-001", "Sprint 1", "2026-04-01", "2026-04-14",
                  capacity_points=40)


@pytest.fixture
def sprint2():
    return Sprint("SP-002", "Sprint 2", "2026-04-15", "2026-04-28",
                  capacity_points=40)


@pytest.fixture
def release1():
    return Release("REL-001", "Release 1.0", "2026-05-01")


# ---------------------------------------------------------------------------
# BacklogItem tests
# ---------------------------------------------------------------------------

def test_item_default_status_is_backlog(must_have_item):
    assert must_have_item.status == BacklogItemStatus.BACKLOG


def test_item_is_must_have(must_have_item):
    assert must_have_item.is_must_have


def test_item_not_must_have(should_have_item):
    assert not should_have_item.is_must_have


def test_item_block(must_have_item):
    must_have_item.block("Waiting for data model approval")
    assert must_have_item.is_blocked
    assert must_have_item.blocked_reason == "Waiting for data model approval"


def test_item_unblock(must_have_item):
    must_have_item.block("Dependency on API")
    must_have_item.unblock()
    assert must_have_item.status == BacklogItemStatus.IN_PROGRESS
    assert must_have_item.blocked_reason == ""


def test_item_unblock_not_blocked_is_noop(must_have_item):
    original_status = must_have_item.status
    must_have_item.unblock()
    assert must_have_item.status == original_status


def test_item_is_done_when_completed():
    item = BacklogItem("US-X", "Done Item", Priority.MUST_HAVE, Cloud.PLATFORM,
                       story_points=3, status=BacklogItemStatus.DONE)
    assert item.is_done


# ---------------------------------------------------------------------------
# Sprint tests
# ---------------------------------------------------------------------------

def test_sprint_initial_status_planned(sprint1):
    assert sprint1.status == SprintStatus.PLANNED


def test_sprint_add_item(sprint1):
    sprint1.add_item("US-001")
    assert "US-001" in sprint1.items


def test_sprint_no_duplicate_items(sprint1):
    sprint1.add_item("US-001")
    sprint1.add_item("US-001")
    assert sprint1.items.count("US-001") == 1


def test_sprint_remove_item(sprint1):
    sprint1.add_item("US-001")
    result = sprint1.remove_item("US-001")
    assert result is True
    assert "US-001" not in sprint1.items


def test_sprint_remove_nonexistent_returns_false(sprint1):
    assert sprint1.remove_item("UNKNOWN") is False


def test_sprint_start(sprint1):
    result = sprint1.start()
    assert result is True
    assert sprint1.is_active


def test_sprint_cannot_start_already_active(sprint1):
    sprint1.start()
    result = sprint1.start()
    assert result is False


def test_sprint_complete(sprint1):
    sprint1.start()
    result = sprint1.complete()
    assert result is True
    assert sprint1.status == SprintStatus.COMPLETED


def test_sprint_cannot_complete_planned(sprint1):
    result = sprint1.complete()
    assert result is False


# ---------------------------------------------------------------------------
# ProjectTracker — backlog management
# ---------------------------------------------------------------------------

def test_tracker_add_and_get_item(tracker, must_have_item):
    tracker.add_item(must_have_item)
    assert tracker.get_item("US-001") is not None


def test_tracker_get_unknown_item_returns_none(tracker):
    assert tracker.get_item("UNKNOWN") is None


def test_tracker_get_items_by_priority(tracker, must_have_item, should_have_item, could_have_item):
    tracker.add_item(must_have_item)
    tracker.add_item(should_have_item)
    tracker.add_item(could_have_item)
    must_haves = tracker.get_items_by_priority(Priority.MUST_HAVE)
    assert len(must_haves) == 1
    assert must_haves[0].item_id == "US-001"


def test_tracker_get_items_by_cloud(tracker, must_have_item, should_have_item):
    tracker.add_item(must_have_item)
    tracker.add_item(should_have_item)
    sales_items = tracker.get_items_by_cloud(Cloud.SALES_CLOUD)
    assert len(sales_items) == 1
    assert sales_items[0].item_id == "US-001"


def test_tracker_get_blocked_items(tracker, must_have_item, should_have_item):
    tracker.add_item(must_have_item)
    tracker.add_item(should_have_item)
    must_have_item.block("API unavailable")
    blocked = tracker.get_blocked_items()
    assert len(blocked) == 1
    assert blocked[0].item_id == "US-001"


def test_tracker_complete_item(tracker, must_have_item):
    tracker.add_item(must_have_item)
    result = tracker.complete_item("US-001")
    assert result is True
    assert tracker.get_item("US-001").is_done


def test_tracker_complete_unknown_item_returns_false(tracker):
    assert tracker.complete_item("UNKNOWN") is False


# ---------------------------------------------------------------------------
# ProjectTracker — sprint management
# ---------------------------------------------------------------------------

def test_tracker_assign_to_sprint(tracker, must_have_item, sprint1):
    tracker.add_item(must_have_item)
    tracker.add_sprint(sprint1)
    result = tracker.assign_to_sprint("US-001", "SP-001")
    assert result is True
    assert "US-001" in sprint1.items
    assert tracker.get_item("US-001").sprint_id == "SP-001"


def test_tracker_assign_unknown_item_returns_false(tracker, sprint1):
    tracker.add_sprint(sprint1)
    assert tracker.assign_to_sprint("UNKNOWN", "SP-001") is False


def test_tracker_assign_unknown_sprint_returns_false(tracker, must_have_item):
    tracker.add_item(must_have_item)
    assert tracker.assign_to_sprint("US-001", "UNKNOWN-SPRINT") is False


def test_tracker_get_active_sprint(tracker, sprint1, sprint2):
    tracker.add_sprint(sprint1)
    tracker.add_sprint(sprint2)
    sprint1.start()
    active = tracker.get_active_sprint()
    assert active is not None
    assert active.sprint_id == "SP-001"


def test_tracker_get_active_sprint_none_when_no_active(tracker, sprint1):
    tracker.add_sprint(sprint1)
    assert tracker.get_active_sprint() is None


def test_tracker_sprint_velocity(tracker, must_have_item, should_have_item, sprint1):
    tracker.add_item(must_have_item)
    tracker.add_item(should_have_item)
    tracker.add_sprint(sprint1)
    tracker.assign_to_sprint("US-001", "SP-001")
    tracker.assign_to_sprint("US-002", "SP-001")
    tracker.complete_item("US-001")
    velocity = tracker.calculate_sprint_velocity("SP-001")
    assert velocity == 8  # only US-001 (8 pts) is done


def test_tracker_sprint_completion_pct(tracker, must_have_item, should_have_item, sprint1):
    tracker.add_item(must_have_item)
    tracker.add_item(should_have_item)
    tracker.add_sprint(sprint1)
    tracker.assign_to_sprint("US-001", "SP-001")
    tracker.assign_to_sprint("US-002", "SP-001")
    tracker.complete_item("US-001")
    pct = tracker.calculate_sprint_completion_pct("SP-001")
    assert pct == pytest.approx(50.0)


def test_tracker_sprint_completion_empty_sprint(tracker, sprint1):
    tracker.add_sprint(sprint1)
    assert tracker.calculate_sprint_completion_pct("SP-001") == 0.0


def test_tracker_sprint_velocity_unknown_sprint(tracker):
    assert tracker.calculate_sprint_velocity("UNKNOWN") == 0


# ---------------------------------------------------------------------------
# ProjectTracker — reporting
# ---------------------------------------------------------------------------

def test_tracker_backlog_summary_empty(tracker):
    summary = tracker.get_backlog_summary()
    assert summary["total_items"] == 0
    assert summary["blocked_items"] == 0


def test_tracker_backlog_summary_counts(tracker, must_have_item, should_have_item):
    tracker.add_item(must_have_item)
    tracker.add_item(should_have_item)
    tracker.complete_item("US-001")
    summary = tracker.get_backlog_summary()
    assert summary["total_items"] == 2
    assert summary["done_story_points"] == 8


def test_tracker_must_have_completion_pct_all_done(tracker, must_have_item):
    tracker.add_item(must_have_item)
    tracker.complete_item("US-001")
    assert tracker.get_must_have_completion_pct() == pytest.approx(100.0)


def test_tracker_must_have_completion_pct_none_done(tracker, must_have_item):
    tracker.add_item(must_have_item)
    assert tracker.get_must_have_completion_pct() == 0.0


def test_tracker_must_have_completion_pct_empty_returns_zero(tracker):
    assert tracker.get_must_have_completion_pct() == 0.0


# ---------------------------------------------------------------------------
# Release tests
# ---------------------------------------------------------------------------

def test_release_add_sprint(release1, sprint1):
    release1.add_sprint("SP-001")
    assert "SP-001" in release1.sprints


def test_release_no_duplicate_sprints(release1):
    release1.add_sprint("SP-001")
    release1.add_sprint("SP-001")
    assert release1.sprints.count("SP-001") == 1


def test_tracker_add_and_get_release(tracker, release1):
    tracker.add_release(release1)
    assert tracker.get_release("REL-001") is not None


def test_tracker_get_unknown_release_returns_none(tracker):
    assert tracker.get_release("UNKNOWN") is None
