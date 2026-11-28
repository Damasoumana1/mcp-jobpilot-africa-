from __future__ import annotations

from pydantic import BaseModel, Field


class LearningResource(BaseModel):
    title: str = Field(description="Resource title")
    url: str = Field(description="URL to access the resource")
    provider: str = Field(description="Platform or creator, e.g. Official Docs, freeCodeCamp")
    type: str = Field(description="Resource type: doc, tutorial, project, course")
    is_free: bool = Field(default=True, description="Whether resource is completely free")
    description: str = Field(description="Brief explanation of what this covers")


class LearningMilestone(BaseModel):
    week: int = Field(ge=1, le=8, description="Target milestone week")
    title: str = Field(description="Milestone theme/objective")
    description: str = Field(description="Detailed milestone guidance")
    skills: list[str] = Field(default_factory=list, description="Target skills for this week")
    tasks: list[str] = Field(default_factory=list, description="Concrete exercises and deliverables")


class SkillGapDetail(BaseModel):
    skill: str = Field(description="Skill name")
    category: str = Field(description="Skill category, e.g. Backend, AI, Database, DevOps")
    priority: str = Field(description="Priority: critical, recommended, bonus")
    estimated_weeks: int = Field(default=1, description="Estimated weeks to acquire foundational competence")
    project_idea: str = Field(description="Practical project idea tailored for early-career developers in Africa")
    resources: list[LearningResource] = Field(default_factory=list, description="Curated free learning resources")


class LearningPlan(BaseModel):
    candidate_id: str
    job_id: str | None = None
    target_role: str
    target_company: str | None = None
    missing_skills: list[str] = Field(default_factory=list)
    skills_detail: list[SkillGapDetail] = Field(default_factory=list)
    milestones: list[LearningMilestone] = Field(default_factory=list)
    summary: str
    created_at: str
