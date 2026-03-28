# Salesforce Project Delivery Framework POC

Salesforce Project Manager POC demonstrating delivery governance: backlog management with MoSCoW prioritisation, sprint/release planning, RAID risk tracking, stakeholder communication, and multi-cloud programme coordination — built for enterprise Salesforce programme management.

## Architecture

```
Salesforce Project Delivery Framework
├── delivery/project_tracker.py  ← Backlog, Sprint & Release Management
│   ├── BacklogItem               ← MoSCoW-prioritised user story with cloud, points, block/unblock
│   ├── Sprint                    ← Sprint lifecycle (Planned→Active→Completed), item assignment
│   ├── Release                   ← Release with sprint grouping and go-live tracking
│   └── ProjectTracker            ← Backlog summary, sprint velocity, Must-Have completion %
└── delivery/raid_log.py         ← RAID Governance: Risks, Assumptions, Issues, Dependencies
    ├── RAIDItem                  ← Risk-scored RAID item with escalation and mitigation
    └── RAIDLog                   ← Risk prioritisation (risk score = Impact×Likelihood), top-N risks
```

## Modules

### `delivery/project_tracker.py`
Salesforce delivery backlog and sprint management:
- `BacklogItem` — MoSCoW-prioritised (Must Have/Should Have/Could Have/Won't Have) backlog item tagged to Salesforce Cloud (Sales/Service/Marketing/Platform/Integration), with block/unblock lifecycle
- `Sprint` — sprint lifecycle management (Planned → Active → Completed), item assignment with deduplication, capacity tracking
- `ProjectTracker` — backlog management: priority/cloud filtering, sprint velocity calculation (story points for DONE items), sprint completion %, Must-Have completion reporting, and full backlog summary

### `delivery/raid_log.py`
Programme-level RAID governance:
- `RAIDItem` — Risk/Assumption/Issue/Dependency item with risk score (Impact × Likelihood: H=3, M=2, L=1 → max 9), escalation to named stakeholder, mitigation recording
- `RAIDLog` — RAID management: type/status filtering, high-impact open items, top-N risk ranking by score, escalated item tracking, steering committee summary

## Running Tests

```bash
python -m pytest tests/ -v
```

**66 tests | 2 modules | 100% passing**

Test coverage:
- `test_project_tracker.py` — 40 tests: backlog item lifecycle, sprint start/complete/velocity, assignment, MoSCoW priority filtering, completion tracking, backlog summary reporting
- `test_raid_log.py` — 26 tests: RAID item risk scoring, escalation/mitigation/close lifecycle, type/status filtering, top-N risk ranking, high-impact detection, summary reporting
