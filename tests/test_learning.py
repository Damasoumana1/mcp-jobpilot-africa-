from __future__ import annotations

import pytest

from jobpilot.models.learning import LearningPlan
from jobpilot.services.learning_service import generate_learning_plan, mark_skill_acquired
from jobpilot.tools.learning_tools import generate_learning_plan_tool, mark_skill_acquired_tool


def test_generate_learning_plan_with_job():
    plan = generate_learning_plan("DAMA-001", job_id="JOB-002", language="fr")
    assert plan["candidate_id"] == "DAMA-001"
    assert plan["job_id"] == "JOB-002"
    assert plan["target_role"] == "AI Automation Engineer"
    assert len(plan["milestones"]) == 4
    assert plan["milestones"][0]["week"] == 1
    assert len(plan["skills_detail"]) > 0
    # JOB-002 requires n8n, PydanticAI
    first_detail = plan["skills_detail"][0]
    assert "resources" in first_detail
    assert len(first_detail["resources"]) >= 1
    assert first_detail["resources"][0]["is_free"] is True


def test_generate_learning_plan_without_job_english():
    plan = generate_learning_plan("DAMA-001", job_id=None, language="en")
    assert plan["candidate_id"] == "DAMA-001"
    assert plan["job_id"] is None
    assert len(plan["milestones"]) == 4
    assert "4-week" in plan["summary"].lower()


def test_mark_skill_acquired():
    res = mark_skill_acquired("DAMA-001", "Docker", level="Advanced", years_experience=1.5)
    assert res["candidate_id"] == "DAMA-001"
    assert res["skill"] == "Docker"
    assert res["level"] == "Advanced"
    assert "Docker" in res["skills"]


def test_learning_tools():
    plan = generate_learning_plan_tool("DAMA-001", job_id="JOB-001", language="fr")
    assert isinstance(plan, LearningPlan)
    assert plan.candidate_id == "DAMA-001"

    res = mark_skill_acquired_tool("DAMA-001", "TypeScript", level="Intermediate")
    assert res["skill"] == "TypeScript"
    assert res["status"] == "acquired"


def test_learning_plan_invalid_candidate():
    with pytest.raises(ValueError, match="Candidate 'UNKNOWN' not found"):
        generate_learning_plan("UNKNOWN")


def test_learning_plan_invalid_job():
    with pytest.raises(ValueError, match="Job 'UNKNOWN' not found"):
        generate_learning_plan("DAMA-001", job_id="UNKNOWN")
