from typing import TypedDict


class AgentState(TypedDict):
    target_role: str
    company_name: str
    job_description: str
    candidate_skills: list[str]
    current_resume: str
    attempts: int

    ats_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    company_research: dict
    interview_questions: dict
    study_handbook: dict
    readiness_score: int
    improvement_suggestions: list[str]
