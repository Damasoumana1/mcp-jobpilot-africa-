from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ChecklistItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    task: str = Field(description="Action item to prepare")
    priority: str = Field(description="Priority level: high, medium, low")
    completed: bool = Field(default=False, description="Whether the preparation step has been completed")


class StarScore(BaseModel):
    situation: int = Field(ge=0, le=100, description="Situation score based on contextualization")
    task: int = Field(ge=0, le=100, description="Task score based on problem/mission clarity")
    action: int = Field(ge=0, le=100, description="Action score based on concrete technical steps")
    result: int = Field(ge=0, le=100, description="Result score based on measured impact and outcomes")
    overall: int = Field(ge=0, le=100, description="Weighted composite STAR score")


class AnswerEvaluation(BaseModel):
    score: int = Field(ge=0, le=100, description="Overall answer score (0-100)")
    star_score: int = Field(ge=0, le=100, description="STAR structure score")
    relevance_score: int = Field(ge=0, le=100, description="Technical and role relevance score")
    clarity_score: int = Field(ge=0, le=100, description="Clarity, structure and conciseness score")
    star_breakdown: dict[str, bool] = Field(description="Detected STAR elements (situation, task, action, result)")
    feedback: str = Field(description="Detailed constructive analysis and guidance")
    strengths: list[str] = Field(default_factory=list, description="Key strengths identified")
    improvements: list[str] = Field(default_factory=list, description="Concrete improvement tips")
    model_answer: str = Field(description="Example high-impact STAR answer")


class InterviewSimulationRecord(BaseModel):
    id: str
    candidate_id: str
    job_id: str
    question: str
    answer: str
    score: int
    star_score: int
    relevance_score: int
    clarity_score: int
    feedback: str
    strengths: list[str]
    improvements: list[str]
    model_answer: str
    created_at: str
