from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.graph.schemas import (
    CompanyResearchOutput,
    GapScoreOutput,
    InterviewPrepOutput,
    ReadinessOutput,
)
from app.graph.state import AgentState

settings = get_settings()

llm_fast = ChatOpenAI(model=settings.model_fast, api_key=settings.openai_api_key, temperature=0)
llm_balanced = ChatOpenAI(model=settings.model_balanced, api_key=settings.openai_api_key, temperature=0.3)
llm_reasoning = ChatOpenAI(model=settings.model_reasoning, api_key=settings.openai_api_key, temperature=0.2)


async def score_fit_node(state: AgentState) -> dict:
    writer = get_stream_writer()
    writer({"type": "step", "node": "score_fit", "message": "Analyzing resume-to-JD skill fit and ATS score..."})

    scorer = llm_fast.with_structured_output(GapScoreOutput)
    result: GapScoreOutput = await scorer.ainvoke(
        f"Target Role: {state['target_role']}\n"
        f"Job Description:\n{state['job_description']}\n\n"
        f"Candidate Skills: {', '.join(state['candidate_skills'])}\n"
        f"Resume:\n{state['current_resume']}\n\n"
        "Score ATS fit (0-100), list matched skills, and list critical missing skills."
    )
    writer({
        "type": "metric",
        "node": "score_fit",
        "message": f"ATS score evaluated at {result.ats_score}/100 (attempt {state['attempts'] + 1}).",
        "ats_score": result.ats_score,
    })
    return {
        "ats_score": result.ats_score,
        "matched_skills": result.matched_skills,
        "missing_skills": result.missing_skills,
    }


def route_after_score(state: AgentState) -> str:
    if state["ats_score"] >= settings.target_ats_score or state["attempts"] >= settings.max_rewrite_attempts:
        return "company_research"
    return "rewrite_resume"


async def rewrite_resume_node(state: AgentState) -> dict:
    writer = get_stream_writer()
    attempt = state["attempts"] + 1
    writer({"type": "step", "node": "rewrite_resume", "message": f"Tailoring resume draft (pass {attempt}/{settings.max_rewrite_attempts})..."})

    response = await llm_reasoning.ainvoke(
        f"Rewrite this resume for {state['target_role']} at {state['company_name']}. "
        "Keep every claim truthful to the original resume—never fabricate jobs or degrees. "
        "Strengthen action verbs, surface matching keywords naturally, and address layout clarity.\n\n"
        f"Job Description:\n{state['job_description']}\n\n"
        f"Missing Skills to Highlight Where Supported: {', '.join(state['missing_skills'])}\n\n"
        f"Current Resume:\n{state['current_resume']}"
    )
    return {"current_resume": response.content, "attempts": attempt}


async def company_research_node(state: AgentState) -> dict:
    writer = get_stream_writer()
    writer({"type": "step", "node": "company_research", "message": f"Synthesizing role & interview expectations for {state['company_name']}..."})

    researcher = llm_reasoning.with_structured_output(CompanyResearchOutput)
    result: CompanyResearchOutput = await researcher.ainvoke(
        f"Company: {state['company_name']}\nRole: {state['target_role']}\n"
        f"Job Description:\n{state['job_description']}\n\n"
        "Summarize what this role likely evaluates in interviews, key engineering/domain focus areas, "
        "and culture signals present in the JD. Be explicit where details are inferred from the JD."
    )
    return {"company_research": result.model_dump()}


async def interview_prep_node(state: AgentState) -> dict:
    writer = get_stream_writer()
    writer({"type": "step", "node": "interview_prep", "message": "Generating technical, HR, and role-specific questions + study notes..."})

    generator = llm_balanced.with_structured_output(InterviewPrepOutput)
    result: InterviewPrepOutput = await generator.ainvoke(
        f"Role: {state['target_role']} at {state['company_name']}\n"
        f"Missing Skills: {', '.join(state['missing_skills'])}\n"
        f"JD:\n{state['job_description']}\n\n"
        "Generate 6 technical questions, 5 HR/behavioral questions, 4 role-specific scenario questions, "
        "and 6 concise study handbook topics prioritized for a fresher/job seeker."
    )
    return {
        "interview_questions": {
            "technical": result.technical,
            "hr": result.hr,
            "role_specific": result.role_specific,
        },
        "study_handbook": {"key_topics": result.key_topics},
    }


async def readiness_node(state: AgentState) -> dict:
    writer = get_stream_writer()
    writer({"type": "step", "node": "readiness", "message": "Computing final readiness score and action plan..."})

    assessor = llm_fast.with_structured_output(ReadinessOutput)
    result: ReadinessOutput = await assessor.ainvoke(
        f"ATS Score: {state['ats_score']}\n"
        f"Matched: {', '.join(state['matched_skills'])}\n"
        f"Missing: {', '.join(state['missing_skills'])}\n"
        "Provide an overall interview readiness score (0-100) and 5 concrete, high-impact preparation actions."
    )
    return {
        "readiness_score": result.readiness_score,
        "improvement_suggestions": result.improvement_suggestions,
    }


def build_career_graph(checkpointer=None):
    builder = StateGraph(AgentState)
    builder.add_node("score_fit", score_fit_node)
    builder.add_node("rewrite_resume", rewrite_resume_node)
    builder.add_node("company_research", company_research_node)
    builder.add_node("interview_prep", interview_prep_node)
    builder.add_node("readiness", readiness_node)

    builder.add_edge(START, "score_fit")
    builder.add_conditional_edges(
        "score_fit",
        route_after_score,
        {"rewrite_resume": "rewrite_resume", "company_research": "company_research"},
    )
    builder.add_edge("rewrite_resume", "score_fit")
    builder.add_edge("company_research", "interview_prep")
    builder.add_edge("interview_prep", "readiness")
    builder.add_edge("readiness", END)
    return builder.compile(checkpointer=checkpointer)
