import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import CandidateProfile, JobAnalysis
from app.db.session import Base, SessionLocal, engine, get_db
from app.graph.workflow import build_career_graph
from app.services.pdf_generator import build_handbook_pdf
from app.services.resume_parser import extract_resume_text

logger = logging.getLogger("employeed")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    pool = AsyncConnectionPool(
        conninfo=settings.psycopg_conninfo,
        max_size=10,
        open=False,
        kwargs={"autocommit": True, "prepare_threshold": 0},
    )
    await pool.open()
    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()
    app.state.graph = build_career_graph(checkpointer=checkpointer)
    app.state.pg_pool = pool
    try:
        yield
    finally:
        await pool.close()


app = FastAPI(title="employeed.ai API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health/ready")
def health_ready(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception:
        return {"status": "degraded"}


@app.post("/api/analyze/stream")
async def analyze_stream(
    request: Request,
    resume: UploadFile = File(...),
    full_name: str = Form(...),
    target_role: str = Form(...),
    company_name: str = Form("Target Company"),
    skills: str = Form(""),
    education: str = Form(""),
    job_description: str = Form(...),
):
    raw_bytes = await resume.read()
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Resume exceeds 5 MB limit.")

    try:
        resume_text = extract_resume_text(resume.filename or "resume.pdf", raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    skill_list = [s.strip() for s in skills.split(",") if s.strip()]
    analysis_id = str(uuid.uuid4())
    thread_id = f"public:{analysis_id}"

    with SessionLocal() as db:
        candidate = CandidateProfile(
            full_name=full_name.strip(),
            education=education.strip() or None,
            skills=skill_list,
            raw_resume_text=resume_text,
            source_filename=resume.filename or "resume.pdf",
        )
        db.add(candidate)
        db.flush()

        analysis = JobAnalysis(
            id=analysis_id,
            candidate_id=candidate.id,
            thread_id=thread_id,
            target_role=target_role.strip(),
            company_name=company_name.strip(),
            job_description=job_description.strip(),
            status="running",
        )
        db.add(analysis)
        db.commit()

    initial_state = {
        "target_role": target_role.strip(),
        "company_name": company_name.strip(),
        "job_description": job_description.strip(),
        "candidate_skills": skill_list,
        "current_resume": resume_text,
        "attempts": 0,
        "ats_score": 0,
        "matched_skills": [],
        "missing_skills": [],
        "company_research": {},
        "interview_questions": {},
        "study_handbook": {},
        "readiness_score": 0,
        "improvement_suggestions": [],
    }
    config = {"configurable": {"thread_id": thread_id}}

    async def event_generator():
        trace: list[dict] = []
        final_state: dict = dict(initial_state)
        try:
            yield f"data: {json.dumps({'type': 'started', 'analysis_id': analysis_id})}\n\n"
            async for mode, chunk in app.state.graph.astream(
                initial_state,
                config=config,
                stream_mode=["custom", "updates"],
            ):
                if await request.is_disconnected():
                    break
                if mode == "custom":
                    trace.append(chunk)
                    yield f"data: {json.dumps(chunk)}\n\n"
                elif mode == "updates":
                    for _, node_update in chunk.items():
                        if isinstance(node_update, dict):
                            final_state.update(node_update)
                await asyncio.sleep(0)

            with SessionLocal() as db:
                row = db.get(JobAnalysis, analysis_id)
                if row:
                    row.status = "completed"
                    row.ats_score = final_state.get("ats_score")
                    row.readiness_score = final_state.get("readiness_score")
                    row.matched_skills = final_state.get("matched_skills", [])
                    row.missing_skills = final_state.get("missing_skills", [])
                    row.tailored_resume = final_state.get("current_resume")
                    row.company_research = final_state.get("company_research", {})
                    row.interview_questions = final_state.get("interview_questions", {})
                    row.study_handbook = final_state.get("study_handbook", {})
                    row.improvement_suggestions = final_state.get("improvement_suggestions", [])
                    row.agent_trace = trace
                    db.commit()

            yield f"data: {json.dumps({'type': 'result', 'analysis_id': analysis_id, 'data': final_state})}\n\n"
        except Exception:
            logger.exception("Analysis failed for thread_id=%s", thread_id)
            with SessionLocal() as db:
                row = db.get(JobAnalysis, analysis_id)
                if row:
                    row.status = "failed"
                    db.commit()
            yield f"data: {json.dumps({'type': 'error', 'message': 'Agent run failed. Please try again.'})}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/analyses/{analysis_id}/handbook.pdf")
def download_handbook(analysis_id: str, db: Session = Depends(get_db)):
    row = db.get(JobAnalysis, analysis_id)
    if not row or row.status != "completed":
        raise HTTPException(status_code=404, detail="Completed analysis not found.")

    pdf_buffer = build_handbook_pdf(
        {
            "candidate_name": row.candidate.full_name,
            "target_role": row.target_role,
            "company_name": row.company_name,
            "readiness_score": row.readiness_score,
            "ats_score": row.ats_score,
            "matched_skills": row.matched_skills,
            "missing_skills": row.missing_skills,
            "improvement_suggestions": row.improvement_suggestions,
            "company_research": row.company_research,
            "interview_questions": row.interview_questions,
            "study_handbook": row.study_handbook,
            "tailored_resume": row.tailored_resume,
        }
    )
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="employeed-ai-handbook-{analysis_id[:8]}.pdf"'},
    )
