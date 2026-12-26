from pydantic import BaseModel, Field


class GapScoreOutput(BaseModel):
    ats_score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    missing_skills: list[str]
    rationale: str


class CompanyResearchOutput(BaseModel):
    overview: str
    interview_focus: list[str]
    culture_signals: list[str]


class InterviewPrepOutput(BaseModel):
    technical: list[str]
    hr: list[str]
    role_specific: list[str]
    key_topics: list[str]


class ReadinessOutput(BaseModel):
    readiness_score: int = Field(ge=0, le=100)
    improvement_suggestions: list[str]
