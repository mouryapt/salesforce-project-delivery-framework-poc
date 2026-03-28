"""Tests for RAID Log governance tracking."""
import pytest
from delivery.raid_log import (
    Impact,
    Likelihood,
    RAIDItem,
    RAIDLog,
    RAIDStatus,
    RAIDType,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def log():
    return RAIDLog()


@pytest.fixture
def high_risk():
    return RAIDItem(
        "RAID-001", RAIDType.RISK, "Data migration delay",
        "Legacy CRM data quality may delay go-live by 2 weeks",
        owner="PM", impact=Impact.HIGH, likelihood=Likelihood.HIGH
    )


@pytest.fixture
def medium_issue():
    return RAIDItem(
        "RAID-002", RAIDType.ISSUE, "Integration API timeout",
        "Third-party API intermittently times out on large payloads",
        owner="Tech Lead", impact=Impact.MEDIUM, likelihood=Likelihood.MEDIUM
    )


@pytest.fixture
def low_assumption():
    return RAIDItem(
        "RAID-003", RAIDType.ASSUMPTION, "Stakeholder availability",
        "Stakeholders will be available for weekly UAT sign-off",
        owner="BA", impact=Impact.LOW, likelihood=Likelihood.LOW
    )


@pytest.fixture
def dependency():
    return RAIDItem(
        "RAID-004", RAIDType.DEPENDENCY, "ERP API availability",
        "Salesforce integration depends on ERP team providing API credentials",
        owner="PM", impact=Impact.HIGH, likelihood=Likelihood.MEDIUM
    )


# ---------------------------------------------------------------------------
# RAIDItem tests
# ---------------------------------------------------------------------------

def test_item_initial_status_open(high_risk):
    assert high_risk.is_open


def test_item_is_high_impact(high_risk):
    assert high_risk.is_high_impact


def test_item_not_high_impact(medium_issue):
    assert not medium_issue.is_high_impact


def test_item_risk_score_high_high():
    item = RAIDItem("R1", RAIDType.RISK, "T", "D", "PM",
                    Impact.HIGH, Likelihood.HIGH)
    assert item.risk_score == 9  # 3 × 3


def test_item_risk_score_medium_medium(medium_issue):
    assert medium_issue.risk_score == 4  # 2 × 2


def test_item_risk_score_low_low(low_assumption):
    assert low_assumption.risk_score == 1  # 1 × 1


def test_item_risk_score_high_low():
    item = RAIDItem("R1", RAIDType.RISK, "T", "D", "PM",
                    Impact.HIGH, Likelihood.LOW)
    assert item.risk_score == 3  # 3 × 1


def test_item_escalate(high_risk):
    high_risk.escalate("Programme Director")
    assert high_risk.status == RAIDStatus.ESCALATED
    assert high_risk.escalated_to == "Programme Director"


def test_item_mitigate(high_risk):
    high_risk.mitigate("Run data quality sprint before migration")
    assert high_risk.status == RAIDStatus.MITIGATED
    assert "data quality" in high_risk.mitigation


def test_item_close(medium_issue):
    medium_issue.close()
    assert medium_issue.status == RAIDStatus.CLOSED


def test_escalated_item_not_open(high_risk):
    high_risk.escalate("Director")
    assert not high_risk.is_open


# ---------------------------------------------------------------------------
# RAIDLog tests
# ---------------------------------------------------------------------------

def test_log_add_and_get_item(log, high_risk):
    log.add_item(high_risk)
    assert log.get_item("RAID-001") is not None


def test_log_get_unknown_returns_none(log):
    assert log.get_item("UNKNOWN") is None


def test_log_get_items_by_type_risks(log, high_risk, medium_issue, low_assumption, dependency):
    log.add_item(high_risk)
    log.add_item(medium_issue)
    log.add_item(low_assumption)
    log.add_item(dependency)
    risks = log.get_items_by_type(RAIDType.RISK)
    assert len(risks) == 1
    assert risks[0].item_id == "RAID-001"


def test_log_get_items_by_type_dependencies(log, dependency):
    log.add_item(dependency)
    deps = log.get_items_by_type(RAIDType.DEPENDENCY)
    assert len(deps) == 1


def test_log_get_items_by_status_open(log, high_risk, medium_issue):
    log.add_item(high_risk)
    log.add_item(medium_issue)
    medium_issue.close()
    open_items = log.get_items_by_status(RAIDStatus.OPEN)
    assert len(open_items) == 1
    assert open_items[0].item_id == "RAID-001"


def test_log_get_high_impact_items(log, high_risk, medium_issue, dependency):
    log.add_item(high_risk)
    log.add_item(medium_issue)
    log.add_item(dependency)
    high_impact = log.get_high_impact_items()
    assert len(high_impact) == 2
    ids = {i.item_id for i in high_impact}
    assert "RAID-001" in ids
    assert "RAID-004" in ids


def test_log_high_impact_excludes_closed(log, high_risk):
    log.add_item(high_risk)
    high_risk.close()
    assert log.get_high_impact_items() == []


def test_log_get_escalated_items(log, high_risk, medium_issue):
    log.add_item(high_risk)
    log.add_item(medium_issue)
    high_risk.escalate("Programme Director")
    escalated = log.get_escalated_items()
    assert len(escalated) == 1
    assert escalated[0].item_id == "RAID-001"


def test_log_get_top_risks(log):
    r1 = RAIDItem("R1", RAIDType.RISK, "T", "D", "PM", Impact.HIGH, Likelihood.HIGH)
    r2 = RAIDItem("R2", RAIDType.RISK, "T", "D", "PM", Impact.MEDIUM, Likelihood.HIGH)
    r3 = RAIDItem("R3", RAIDType.RISK, "T", "D", "PM", Impact.LOW, Likelihood.LOW)
    log.add_item(r1)
    log.add_item(r2)
    log.add_item(r3)
    top_risks = log.get_top_risks(n=2)
    assert len(top_risks) == 2
    assert top_risks[0].item_id == "R1"  # score 9
    assert top_risks[1].item_id == "R2"  # score 6


def test_log_get_top_risks_excludes_closed(log):
    r1 = RAIDItem("R1", RAIDType.RISK, "T", "D", "PM", Impact.HIGH, Likelihood.HIGH)
    r1.close()
    log.add_item(r1)
    top_risks = log.get_top_risks()
    assert len(top_risks) == 0


def test_log_get_top_risks_returns_fewer_than_n(log, high_risk):
    log.add_item(high_risk)
    top_risks = log.get_top_risks(n=5)
    assert len(top_risks) == 1


# ---------------------------------------------------------------------------
# RAIDLog — summary
# ---------------------------------------------------------------------------

def test_log_summary_empty(log):
    summary = log.get_summary()
    assert summary["total_items"] == 0
    assert summary["open_high_impact"] == 0
    assert summary["escalated"] == 0


def test_log_summary_counts(log, high_risk, medium_issue, low_assumption, dependency):
    log.add_item(high_risk)
    log.add_item(medium_issue)
    log.add_item(low_assumption)
    log.add_item(dependency)
    high_risk.escalate("Director")
    summary = log.get_summary()
    assert summary["total_items"] == 4
    assert summary["by_type"]["Risk"] == 1
    assert summary["by_type"]["Issue"] == 1
    assert summary["by_type"]["Assumption"] == 1
    assert summary["by_type"]["Dependency"] == 1
    assert summary["escalated"] == 1


def test_log_summary_open_high_impact(log, high_risk, medium_issue, dependency):
    log.add_item(high_risk)
    log.add_item(medium_issue)
    log.add_item(dependency)
    summary = log.get_summary()
    assert summary["open_high_impact"] == 2
