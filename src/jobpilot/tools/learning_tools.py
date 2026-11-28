from __future__ import annotations

from jobpilot.mcp_app import mcp
from jobpilot.models.learning import LearningPlan
from jobpilot.services.learning_service import generate_learning_plan, mark_skill_acquired


@mcp.tool(name="generate_learning_plan")
def generate_learning_plan_tool(
    candidate_id: str,
    job_id: str | None = None,
    language: str = "fr",
) -> LearningPlan:
    """Generate a personalized, milestone-driven learning plan with free resources to bridge skill gaps."""
    plan = generate_learning_plan(
        candidate_id=candidate_id,
        job_id=job_id,
        language=language,
    )
    return LearningPlan.model_validate(plan)


@mcp.tool(name="mark_skill_acquired")
def mark_skill_acquired_tool(
    candidate_id: str,
    skill_name: str,
    level: str = "Intermediate",
) -> dict:
    """Mark a technical or soft skill as acquired on a candidate's profile to improve matching scores."""
    return mark_skill_acquired(
        candidate_id=candidate_id,
        skill_name=skill_name,
        level=level,
    )
