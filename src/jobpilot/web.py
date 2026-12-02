from __future__ import annotations

import json
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from pydantic import ValidationError

from jobpilot.models.job_analysis import JobAnalysisRequest
from jobpilot.models.web_requests import (
    CandidateRequest,
    CompleteSkillRequest,
    InterviewEvaluateRequest,
    InterviewRequest,
    LearningPlanRequest,
)
from jobpilot.models.application import ApplicationUpdate
from jobpilot.services.job_analysis_service import analyze_job, list_job_analyses

from jobpilot.database.connection import init_db
from jobpilot.database.seed import seed_demo_data
from jobpilot.services.application_service import (
    create_application,
    create_application_if_absent,
    export_applications_csv,
    generate_cover_letter,
    list_applications,
    update_application,
)
from jobpilot.services.candidate_service import get_candidate, list_candidates, upsert_candidate
from jobpilot.services.interview_service import (
    evaluate_interview_answer,
    generate_interview_questions,
    get_application_checklist,
    list_interview_simulations,
    save_interview_simulation,
)
from jobpilot.services.learning_service import generate_learning_plan, mark_skill_acquired
from jobpilot.services.job_service import create_job, get_job, search_jobs
from jobpilot.services.matching_service import match_candidate_to_job
from jobpilot.services.resume_service import parse_resume
from jobpilot.geography import COUNTRIES, REGIONS
from jobpilot.services.source_service import (
    GreenhouseRequest,
    LeverRequest,
    RemoteFeedRequest,
    import_greenhouse,
    import_lever,
    import_remote_feed,
    list_source_refresh_runs,
    refresh_configured_sources,
    check_expired_jobs,
    find_duplicate_jobs,
)
from jobpilot.services.resume_variant_service import (
    delete_resume_variant,
    list_resume_variants,
    save_resume_variant,
    tailor_resume_for_job,
)
from jobpilot.services.security_service import (
    SecurityMiddleware,
    list_audit_logs,
    record_audit_log,
)
from jobpilot.services.recruiter_service import (
    create_recruiter_job,
    export_job_applicants_ats,
    list_recruiter_jobs,
    search_discoverable_candidates,
    set_candidate_recruiter_visibility,
)
from jobpilot.services.pdf_service import MAX_PDF_BYTES, PdfExtractionError, extract_pdf_isolated
from jobpilot.services.application_pack_service import PackRequest, PackDownload, prepare_application_pack, build_pack_zip
from jobpilot.services.messaging_service import (
    find_messaging_candidate,
    link_messaging_account,
    list_messaging_subscriptions,
    log_messaging_action,
    parse_telegram_update,
    parse_whatsapp_update,
    send_messaging_message,
    unlink_messaging_account,
    verify_telegram_webhook,
    verify_whatsapp_webhook,
)
from jobpilot.services.job_alert_service import (
    action_job_alert,
    find_personalized_job_alerts,
    get_job_alert_preferences,
    list_job_alert_history,
    update_job_alert_preferences,
)
from jobpilot.services.scheduler_service import scheduler_manager
from starlette.concurrency import run_in_threadpool

from jobpilot.models.auth import (
    AccountUpdateRequest,
    LoginRequest,
    PasswordChangeRequest,
    RegisterRequest,
)
from jobpilot.config import DEBUG
from jobpilot.services.auth_service import (
    create_session,
    change_password,
    delete_session,
    delete_user,
    get_session_user,
    register_user,
    update_user,
)


SESSION_COOKIE = "jobpilot_session"


def current_user(request: Request) -> dict | None:
    return get_session_user(request.cookies.get(SESSION_COOKIE))


def can_access_candidate(user: dict | None, candidate_id: str) -> bool:
    return get_candidate(
        candidate_id,
        owner_user_id=user["id"] if user else None,
        public_only=user is None,
    ) is not None


STATIC_DIR = Path(__file__).resolve().parent / "static"


async def api_auth_register(request: Request) -> JSONResponse:
    try:
        payload = RegisterRequest.model_validate(await request.json())
    except (ValueError, ValidationError):
        return JSONResponse({"error": "Invalid registration data"}, status_code=400)
    try:
        user = register_user(payload.email, payload.password, payload.full_name)
        session_user, token, expires = create_session(payload.email, payload.password)
        response = JSONResponse(session_user, status_code=201)
        response.set_cookie(
            SESSION_COOKIE,
            token,
            httponly=True,
            secure=not DEBUG,
            samesite="lax",
            expires=expires,
            path="/",
        )
        return response
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=409)


async def api_auth_login(request: Request) -> JSONResponse:
    try:
        payload = LoginRequest.model_validate(await request.json())
    except (ValueError, ValidationError):
        return JSONResponse({"error": "Invalid login data"}, status_code=400)
    try:
        user, token, expires = create_session(payload.email, payload.password)
        record_audit_log(
            action="auth.login",
            resource_type="user",
            resource_id=user["id"],
            user_id=user["id"],
            ip_address=request.client.host if request.client else None,
        )
        response = JSONResponse(user)
        response.set_cookie(
            SESSION_COOKIE,
            token,
            httponly=True,
            secure=not DEBUG,
            samesite="lax",
            expires=expires,
            path="/",
        )
        return response
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=401)


async def api_auth_logout(request: Request) -> JSONResponse:
    delete_session(request.cookies.get(SESSION_COOKIE))
    response = JSONResponse({"ok": True})
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


async def api_auth_me(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    return JSONResponse(user)


async def api_auth_update(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = AccountUpdateRequest.model_validate(await request.json())
    except (ValueError, ValidationError):
        return JSONResponse({"error": "Invalid account data"}, status_code=400)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        return JSONResponse({"error": "At least one account field is required"}, status_code=400)
    try:
        return JSONResponse(update_user(user["id"], **changes))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=409)


async def api_auth_change_password(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = PasswordChangeRequest.model_validate(await request.json())
    except (ValueError, ValidationError):
        return JSONResponse({"error": "Invalid password data"}, status_code=400)
    try:
        change_password(user["id"], payload.current_password, payload.new_password)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    response = JSONResponse({"ok": True})
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


async def api_auth_delete(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    delete_user(user["id"])
    response = JSONResponse({"ok": True})
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


async def api_job_analysis(request: Request) -> JSONResponse:
    if request.method == "GET":
        candidate_id = request.query_params.get("candidate_id", "").strip()
        if not candidate_id:
            return JSONResponse({"error": "candidate_id is required"}, status_code=400)
        if not can_access_candidate(current_user(request), candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        try:
            return JSONResponse([r.model_dump(mode="json") for r in list_job_analyses(candidate_id)])
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=404)
    try:
        payload = await request.json()
        analysis_request = JobAnalysisRequest.model_validate(payload)
    except (ValueError, ValidationError):
        return JSONResponse({"error": "Invalid request: candidate_id and job_text (30–20000 characters) are required; source_url must use HTTPS."}, status_code=400)
    if not can_access_candidate(current_user(request), analysis_request.candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        report = analyze_job(analysis_request, save=request.url.path == "/api/job-analyses")
        return JSONResponse(report.model_dump(mode="json"), status_code=201 if report.id else 200)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=404)


async def index(request: Request) -> Response:
    """Serve the single page application HTML."""
    html_file = STATIC_DIR / "index.html"
    return HTMLResponse(html_file.read_text(encoding="utf-8"))


async def pwa_manifest(request: Request) -> Response:
    """Serve the Web App Manifest from root scope."""
    manifest_file = STATIC_DIR / "manifest.webmanifest"
    if not manifest_file.exists():
        return JSONResponse({"error": "Manifest not found"}, status_code=404)
    return Response(
        manifest_file.read_text(encoding="utf-8"),
        media_type="application/manifest+json",
    )


async def pwa_service_worker(request: Request) -> Response:
    """Serve the PWA Service Worker script from root scope."""
    sw_file = STATIC_DIR / "sw.js"
    if not sw_file.exists():
        return Response("// Service worker not built", media_type="application/javascript", status_code=404)
    return Response(
        sw_file.read_text(encoding="utf-8"),
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/"},
    )


async def pwa_icon(request: Request) -> Response:
    """Serve the PWA SVG icon from root scope."""
    icon_file = STATIC_DIR / "icon.svg"
    if not icon_file.exists():
        return Response("Not found", status_code=404)
    return Response(icon_file.read_text(encoding="utf-8"), media_type="image/svg+xml")


async def api_jobs(request: Request) -> JSONResponse:
    if request.method == "GET":
        country = request.query_params.get("country")
        if country == "all":
            country = None
        remote_only = request.query_params.get("remote_only") == "true"
        keywords_param = request.query_params.get("keywords")
        keywords = [k.strip() for k in keywords_param.split(",") if k.strip()] if keywords_param else None

        region = request.query_params.get("region") or None
        if region and region not in {r["id"] for r in REGIONS}:
            return JSONResponse({"error": "Unknown region"}, status_code=400)
        jobs = search_jobs(keywords=keywords, country=country, remote_only=remote_only, region=region)
        return JSONResponse(jobs)
    elif request.method == "POST":
        payload = await request.json()
        required = ["id", "title", "company"]
        for field in required:
            if not payload.get(field):
                return JSONResponse({"error": f"Field '{field}' is required"}, status_code=400)
        
        job = create_job(
            id=payload["id"],
            title=payload["title"],
            company=payload["company"],
            country=payload.get("country"),
            remote_allowed=payload.get("remote_allowed", False),
            employment_type=payload.get("employment_type", "internship"),
            duration_months=payload.get("duration_months"),
            compensation=payload.get("compensation"),
            description=payload.get("description"),
            application_url=payload.get("application_url"),
            closing_date=payload.get("closing_date"),
            skills=payload.get("skills", []),
        )
        return JSONResponse(job, status_code=201)


async def api_job_detail(request: Request) -> JSONResponse:
    job_id = request.path_params["job_id"]
    job = get_job(job_id)
    if not job:
        return JSONResponse({"error": f"Job '{job_id}' not found"}, status_code=404)
    return JSONResponse(job)


async def api_candidates(request: Request) -> JSONResponse:
    user = current_user(request)
    if request.method == "GET":
        candidates = (
            list_candidates(owner_user_id=user["id"])
            if user
            else list_candidates(public_only=True)
        )
        return JSONResponse(candidates)
    elif request.method == "POST":
        try:
            payload = CandidateRequest.model_validate(await request.json())
        except ValueError:
            return JSONResponse({"error": "Valid id, full_name, country and skills are required"}, status_code=400)
        fields = payload.model_dump(exclude={"id"})
        if not user:
            existing = get_candidate(payload.id)
            if existing and existing.get("owner_user_id") is not None:
                return JSONResponse({"error": "Candidate belongs to another user"}, status_code=403)
            candidate = upsert_candidate(candidate_id=payload.id, **fields)
            return JSONResponse(candidate, status_code=201)
        existing = get_candidate(payload.id)
        if existing and existing.get("owner_user_id") != user["id"]:
            return JSONResponse({"error": "Candidate belongs to another user"}, status_code=403)
        candidate = upsert_candidate(
            candidate_id=payload.id,
            owner_user_id=user["id"],
            **fields,
        )
        from jobpilot.database.connection import get_connection
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE users SET candidate_id = ? WHERE id = ?",
                (payload.id, user["id"]),
            )
            conn.commit()
        finally:
            conn.close()
        return JSONResponse(candidate, status_code=201)


async def api_application_pack(request: Request) -> Response:
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > 2_500_000:
            return JSONResponse({"error": "Pack request too large"}, status_code=413)
    try:
        payload = json.loads(body)
        if request.url.path.endswith("/download"):
            pack = PackDownload.model_validate(payload)
            archive = build_pack_zip(pack)
            return Response(archive, media_type="application/zip", headers={
                "Content-Disposition": 'attachment; filename="jobpilot-application-pack.zip"',
                "Cache-Control": "no-store",
            })
        pack_request = PackRequest.model_validate(payload)
    except ValueError:
        return JSONResponse({"error": "Invalid application pack request"}, status_code=400)
    if not can_access_candidate(current_user(request), pack_request.candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        return JSONResponse(prepare_application_pack(pack_request), headers={"Cache-Control": "no-store"})
    except LookupError:
        return JSONResponse({"error": "Candidate or job not found"}, status_code=404)
    except ValueError:
        return JSONResponse({"error": "Application pack content exceeds the supported size"}, status_code=400)


async def api_extract_resume_pdf(request: Request) -> JSONResponse:
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/pdf":
        return JSONResponse({"error": "pdf_required"}, status_code=415)
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_PDF_BYTES:
            return JSONResponse({"error": "pdf_too_large"}, status_code=413)
    try:
        result = await run_in_threadpool(extract_pdf_isolated, bytes(content))
        return JSONResponse(result)
    except PdfExtractionError as exc:
        return JSONResponse({"error": exc.code}, status_code=422)


async def api_parse_resume(request: Request) -> JSONResponse:
    payload = await request.json()
    resume_text = payload.get("resume_text")
    if not resume_text:
        return JSONResponse({"error": "resume_text is required"}, status_code=400)
    
    candidate_id = payload.get("candidate_id", "DAMA-001")
    auto_save = payload.get("auto_save", False)
    user = current_user(request)
    if auto_save and not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)

    try:
        parsed = parse_resume(
            resume_text=resume_text,
            candidate_id=candidate_id,
            auto_save=auto_save,
        )
        return JSONResponse(parsed)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_candidate_detail(request: Request) -> JSONResponse:
    user = current_user(request)
    candidate_id = request.path_params["candidate_id"]
    candidate = (
        get_candidate(candidate_id, owner_user_id=user["id"])
        if user
        else get_candidate(candidate_id, public_only=True)
    )
    if not candidate:
        return JSONResponse({"error": f"Candidate '{candidate_id}' not found"}, status_code=404)
    return JSONResponse(candidate)


async def api_match(request: Request) -> JSONResponse:
    payload = await request.json()
    candidate_id = payload.get("candidate_id")
    job_id = payload.get("job_id")
    if not candidate_id or not job_id:
        return JSONResponse({"error": "candidate_id and job_id are required"}, status_code=400)
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)

    try:
        result = match_candidate_to_job(candidate_id=candidate_id, job_id=job_id)
        return JSONResponse(result)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_applications(request: Request) -> JSONResponse:
    user = current_user(request)
    if request.method == "GET":
        candidate_id = request.query_params.get("candidate_id")
        if candidate_id and not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        apps = list_applications(
            candidate_id=candidate_id,
            owner_user_id=user["id"] if user else None,
            public_only=user is None,
        )
        return JSONResponse(apps)
    elif request.method == "POST":
        payload = await request.json()
        candidate_id = payload.get("candidate_id")
        job_id = payload.get("job_id")
        status = payload.get("status", "saved")
        try:
            if not candidate_id or not job_id:
                return JSONResponse({"error": "candidate_id and job_id are required"}, status_code=400)
            if not can_access_candidate(user, candidate_id):
                return JSONResponse({"error": "Candidate not found"}, status_code=404)
            app = create_application(candidate_id=candidate_id, job_id=job_id, status=status)
            return JSONResponse(app, status_code=201)
        except ValueError as e:
            return JSONResponse({"error": str(e)}, status_code=400)


async def api_save_application(request: Request) -> JSONResponse:
    user = current_user(request)
    payload = await request.json()
    candidate_id = payload.get("candidate_id")
    job_id = payload.get("job_id")
    if not candidate_id or not job_id:
        return JSONResponse({"error": "candidate_id and job_id are required"}, status_code=400)
    try:
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        application, created = create_application_if_absent(candidate_id, job_id)
        return JSONResponse(application, status_code=201 if created else 200)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_update_application(request: Request) -> JSONResponse:
    user = current_user(request)
    app_id = request.path_params["application_id"]
    try:
        payload = ApplicationUpdate.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "Invalid update: use a valid status, next_action (max 500 characters), notes or follow_up_date (YYYY-MM-DD). Use null to clear a reminder."}, status_code=400)
    try:
        if user:
            from jobpilot.database.connection import get_connection
            conn = get_connection()
            try:
                owned = conn.execute(
                    """
                    SELECT 1
                    FROM applications a
                    JOIN candidates c ON c.id = a.candidate_id
                    WHERE a.id = ? AND c.owner_user_id = ?
                    """,
                    (app_id, user["id"]),
                ).fetchone()
            finally:
                conn.close()
            if not owned:
                return JSONResponse({"error": "Application not found"}, status_code=404)
        updated = update_application(app_id, payload.model_dump(exclude_unset=True))
        return JSONResponse(updated)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_cover_letter(request: Request) -> JSONResponse:
    payload = await request.json()
    candidate_id = payload.get("candidate_id")
    job_id = payload.get("job_id")
    tone = payload.get("tone", "professional")
    language = payload.get("language", "fr")
    if candidate_id and not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        result = generate_cover_letter(candidate_id=candidate_id, job_id=job_id, tone=tone, language=language)
        return JSONResponse(result)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_interview_questions(request: Request) -> JSONResponse:
    try:
        payload = InterviewRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "candidate_id, job_id and a number between 1 and 12 are required"}, status_code=400)
    candidate_id, job_id, number = payload.candidate_id, payload.job_id, payload.number
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        questions = generate_interview_questions(candidate_id=candidate_id, job_id=job_id, number=number)
        return JSONResponse(questions)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_interview_checklist(request: Request) -> JSONResponse:
    try:
        payload = InterviewRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "candidate_id and job_id are required"}, status_code=400)
    candidate_id, job_id = payload.candidate_id, payload.job_id
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        checklist = get_application_checklist(candidate_id=candidate_id, job_id=job_id)
        return JSONResponse(checklist)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_interview_evaluate(request: Request) -> JSONResponse:
    try:
        payload = InterviewEvaluateRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "candidate_id, job_id, question, and answer are required"}, status_code=400)
    candidate_id = payload.candidate_id
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        evaluation = evaluate_interview_answer(
            candidate_id=candidate_id,
            job_id=payload.job_id,
            question=payload.question,
            answer=payload.answer,
            language=payload.language,
        )
        sim = save_interview_simulation(
            candidate_id=candidate_id,
            job_id=payload.job_id,
            question=payload.question,
            answer=payload.answer,
            evaluation=evaluation,
        )
        evaluation["simulation_id"] = sim["id"]
        return JSONResponse(evaluation)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_interview_simulations(request: Request) -> JSONResponse:
    candidate_id = (request.query_params.get("candidate_id") or "").strip()
    if not candidate_id:
        return JSONResponse({"error": "candidate_id is required"}, status_code=400)
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        limit = int(request.query_params.get("limit", "20"))
    except ValueError:
        limit = 20
    sims = list_interview_simulations(candidate_id, limit=limit)
    return JSONResponse(sims)


async def api_learning_plan(request: Request) -> JSONResponse:
    try:
        payload = LearningPlanRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "candidate_id is required"}, status_code=400)
    candidate_id = payload.candidate_id
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        plan = generate_learning_plan(
            candidate_id=candidate_id,
            job_id=payload.job_id,
            language=payload.language,
        )
        return JSONResponse(plan)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_complete_skill(request: Request) -> JSONResponse:
    try:
        payload = CompleteSkillRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "candidate_id and skill_name are required"}, status_code=400)
    candidate_id = payload.candidate_id
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        result = mark_skill_acquired(
            candidate_id=candidate_id,
            skill_name=payload.skill_name,
            level=payload.level,
        )
        return JSONResponse(result)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def api_applications_export(request: Request) -> Response:
    user = current_user(request)
    candidate_id = request.query_params.get("candidate_id", "").strip() or None
    if candidate_id and not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    owner_user_id = user["id"] if user else None
    csv_content = export_applications_csv(candidate_id=candidate_id, owner_user_id=owner_user_id)
    record_audit_log(
        action="applications.export_csv",
        resource_type="candidate",
        resource_id=candidate_id,
        user_id=owner_user_id,
        ip_address=request.client.host if request.client else None,
    )
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="candidatures_jobpilot.csv"'},
    )


async def api_copilot_chat(request: Request) -> JSONResponse:
    """Intelligent assistant endpoint answering user queries using local services."""
    payload = await request.json()
    message = (payload.get("message") or "").lower().strip()
    candidate_id = payload.get("candidate_id", "DAMA-001")
    if not can_access_candidate(current_user(request), candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)

    if not message:
        return JSONResponse({"reply": "Bonjour ! Posez-moi une question sur les offres tech, votre matching ou vos entretiens."})

    # 1. Search jobs query
    if any(w in message for w in ["job", "offre", "stage", "emploi", "poste", "trouve", "cherche"]):
        remote = "remote" in message or "télétravail" in message
        keywords = []
        for kw in ["python", "rag", "fastapi", "sql", "docker", "langgraph"]:
            if kw in message:
                keywords.append(kw)
        jobs = search_jobs(keywords=keywords or None, remote_only=remote)
        if jobs:
            res_list = [f"• **{j['title']}** chez {j['company']} ({j['country'] or 'Remote'})" for j in jobs[:4]]
            return JSONResponse({
                "reply": f"Voici les opportunités identifiées ({len(jobs)} trouvées) :\n\n" + "\n".join(res_list) + "\n\nVous pouvez cliquer sur **Offres Tech** ou **Matching IA** pour analyser votre profil."
            })
        else:
            return JSONResponse({"reply": "Aucune offre ne correspond exactement à ces critères. Essayez avec un mot-clé plus large comme 'Python'."})

    # 2. Matching query
    if any(w in message for w in ["match", "score", "compatibilité", "profil"]):
        jobs = search_jobs()
        if jobs:
            target_job = jobs[0]
            m = match_candidate_to_job(candidate_id, target_job["id"])
            return JSONResponse({
                "reply": f"📊 Votre score de matching avec **{target_job['title']} chez {target_job['company']}** est de **{m['match_score']}%**.\n\n"
                         f"✅ **Compétences en commun :** {', '.join(m['matching_skills']) or 'Aucune'}\n"
                         f"⚠️ **Lacunes :** {', '.join(m['missing_skills']) or 'Toutes validées !'}\n"
                         f"💡 **Conseil :** {m['recommendations'][0] if m['recommendations'] else ''}"
            })

    # 3. Interview query
    if any(w in message for w in ["entretien", "question", "interview", "checklist"]):
        jobs = search_jobs()
        if jobs:
            target_job = jobs[0]
            questions = generate_interview_questions(candidate_id, target_job["id"], number=3)
            q_formatted = "\n".join(f"{i+1}. {q}" for i, q in enumerate(questions))
            return JSONResponse({
                "reply": f"🎙️ Voici 3 questions clés pour l'offre **{target_job['title']} chez {target_job['company']}** :\n\n{q_formatted}\n\nRetrouvez la checklist complète dans l'onglet **Studio d'Entretien** !"
            })

    # Default assistance
    return JSONResponse({
        "reply": "Je suis **JobPilot Copilot**, votre assistant carrière tech en Afrique. Vous pouvez me demander :\n\n"
                 "• *'Trouve-moi des stages en télétravail'* \n"
                 "• *'Quel est mon matching avec les offres d'IA ?'* \n"
                 "• *'Prépare mes questions d'entretien'*"
    })


def _messaging_reply(candidate_id: str, message: str) -> str:
    normalized = message.lower().strip()
    if normalized in {"/start", "aide", "help"} or normalized.startswith("/help"):
        return (
            "JobPilot Afrique\n"
            "Commandes disponibles:\n"
            "- offres\n"
            "- matching\n"
            "- entretien\n"
            "- aide"
        )
    if any(word in normalized for word in ("offre", "job", "emploi", "stage")):
        jobs = search_jobs()[:5]
        if not jobs:
            return "Aucune offre n'est disponible pour le moment."
        return "Offres actuelles:\n" + "\n".join(
            f"- {job['title']} chez {job['company']} ({job['country'] or 'Remote'})"
            for job in jobs
        )
    if any(word in normalized for word in ("matching", "score", "profil")):
        jobs = search_jobs()
        if not jobs:
            return "Aucune offre disponible pour calculer un matching."
        result = match_candidate_to_job(candidate_id, jobs[0]["id"])
        return (
            f"Score avec {jobs[0]['title']} chez {jobs[0]['company']}: "
            f"{result['match_score']}%\n"
            f"Compétences communes: {', '.join(result['matching_skills']) or 'Aucune'}"
        )
    if any(word in normalized for word in ("entretien", "interview", "question")):
        jobs = search_jobs()
        if not jobs:
            return "Aucune offre disponible pour préparer un entretien."
        questions = generate_interview_questions(candidate_id, jobs[0]["id"], number=3)
        return "Questions proposées:\n" + "\n".join(
            f"{index}. {question}" for index, question in enumerate(questions, 1)
        )
    return "Commande inconnue. Envoyez \"aide\" pour voir les options."


async def api_messaging_link(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = await request.json()
        candidate_id = str(payload.get("candidate_id") or "").strip()
        provider = str(payload.get("provider") or "").strip().lower()
        external_id = str(payload.get("external_id") or "").strip()
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        subscription = link_messaging_account(candidate_id, provider, external_id)
        log_messaging_action(candidate_id, provider, external_id, "linked")
        return JSONResponse(subscription, status_code=201)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_messaging_subscriptions(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    candidate_id = request.query_params.get("candidate_id", "").strip()
    if not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    return JSONResponse(list_messaging_subscriptions(candidate_id))


async def api_messaging_unlink(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = await request.json()
        candidate_id = str(payload.get("candidate_id") or "").strip()
        provider = str(payload.get("provider") or "").strip().lower()
        external_id = str(payload.get("external_id") or "").strip()
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        unlink_messaging_account(candidate_id, provider, external_id)
        log_messaging_action(candidate_id, provider, external_id, "unlinked")
        return JSONResponse({"ok": True})
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_telegram_webhook(request: Request) -> JSONResponse:
    if not verify_telegram_webhook(request):
        return JSONResponse({"error": "Invalid webhook secret"}, status_code=403)
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)
    parsed = parse_telegram_update(payload)
    if not parsed:
        return JSONResponse({"ok": True})
    external_id, message = parsed
    candidate_id = find_messaging_candidate("telegram", external_id)
    reply = _messaging_reply(candidate_id, message) if candidate_id else (
        "Votre compte n'est pas lie. Utilisez JobPilot Afrique sur le web puis liez ce chat Telegram."
    )
    log_messaging_action(candidate_id, "telegram", external_id, "command", {"message": message})
    send_messaging_message("telegram", external_id, reply)
    return JSONResponse({"ok": True})


async def api_whatsapp_webhook(request: Request) -> JSONResponse:
    if request.method == "GET":
        mode = request.query_params.get("hub.mode")
        challenge = request.query_params.get("hub.challenge")
        verify_token = request.query_params.get("hub.verify_token")
        configured = os.getenv("WHATSAPP_VERIFY_TOKEN")
        if mode == "subscribe" and configured and secrets.compare_digest(verify_token or "", configured):
            return Response(content=challenge or "", media_type="text/plain")
        return JSONResponse({"error": "Verification failed"}, status_code=403)

    body = await request.body()
    if not verify_whatsapp_webhook(request, body):
        return JSONResponse({"error": "Invalid webhook signature"}, status_code=403)
    try:
        payload = json.loads(body)
    except Exception:
        return JSONResponse({"error": "Invalid JSON"}, status_code=400)
    parsed = parse_whatsapp_update(payload)
    if not parsed:
        return JSONResponse({"ok": True})
    external_id, message = parsed
    candidate_id = find_messaging_candidate("whatsapp", external_id)
    reply = _messaging_reply(candidate_id, message) if candidate_id else (
        "Votre compte n'est pas lie. Utilisez JobPilot Afrique sur le web puis liez ce numero WhatsApp."
    )
    log_messaging_action(candidate_id, "whatsapp", external_id, "command", {"message": message})
    send_messaging_message("whatsapp", external_id, reply)
    return JSONResponse({"ok": True})


async def api_messaging_alert(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = await request.json()
        candidate_id = str(payload.get("candidate_id") or "").strip()
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        jobs = search_jobs()[:5]
        text = "Nouvelles opportunites JobPilot:\n" + "\n".join(
            f"- {job['title']} chez {job['company']} ({job['country'] or 'Remote'})"
            for job in jobs
        ) if jobs else "Aucune nouvelle offre pour le moment."

        sent = 0
        subscriptions = list_messaging_subscriptions(candidate_id)
        for subscription in subscriptions:
            if not subscription["enabled"]:
                continue
            if send_messaging_message(subscription["provider"], subscription["external_id"], text):
                sent += 1
                log_messaging_action(
                    candidate_id,
                    subscription["provider"],
                    subscription["external_id"],
                    "alert",
                    {"jobs": len(jobs)},
                )
        return JSONResponse({"ok": True, "sent": sent})
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_job_alert_preferences(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    candidate_id = request.query_params.get("candidate_id", "").strip()
    if request.method == "GET":
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        return JSONResponse(get_job_alert_preferences(candidate_id))
    try:
        payload = await request.json()
        candidate_id = str(payload.pop("candidate_id", "")).strip()
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        preferences = update_job_alert_preferences(candidate_id, **payload)
        return JSONResponse(preferences)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except TypeError:
        return JSONResponse({"error": "Invalid alert preferences"}, status_code=400)


async def api_job_alert_preview(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = await request.json()
        candidate_id = str(payload.get("candidate_id") or "").strip()
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        return JSONResponse(find_personalized_job_alerts(candidate_id, preview=True))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_job_alert_run(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = await request.json()
        candidate_id = str(payload.get("candidate_id") or "").strip()
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        result = find_personalized_job_alerts(candidate_id)

        messaging_sent = 0
        if result["alerts"]:
            text = "JobPilot - nouvelles offres personnalisees:\n" + "\n".join(
                f"- {alert['title']} chez {alert['company']} ({alert['match_score']}%)"
                for alert in result["alerts"][:5]
            )
            for subscription in list_messaging_subscriptions(candidate_id):
                if send_messaging_message(
                    subscription["provider"],
                    subscription["external_id"],
                    text,
                ):
                    messaging_sent += 1
        result["messaging_sent"] = messaging_sent
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_job_alert_history(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    candidate_id = request.query_params.get("candidate_id", "").strip()
    if not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        limit = int(request.query_params.get("limit", "50"))
    except ValueError:
        limit = 50
    return JSONResponse(list_job_alert_history(candidate_id, limit))


async def api_job_alert_action(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        payload = await request.json()
        candidate_id = str(payload.get("candidate_id") or "").strip()
        job_id = str(payload.get("job_id") or "").strip()
        action = str(payload.get("action") or "").strip()
        if not can_access_candidate(user, candidate_id):
            return JSONResponse({"error": "Candidate not found"}, status_code=404)
        return JSONResponse(action_job_alert(candidate_id, job_id, action))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_geography(request: Request) -> JSONResponse:
    return JSONResponse({"countries": COUNTRIES, "regions": REGIONS})


async def api_greenhouse_import(request: Request) -> JSONResponse:
    try:
        payload = GreenhouseRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "Invalid board, company or save flag"}, status_code=400)
    try:
        result = await run_in_threadpool(import_greenhouse, payload)
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=502)


async def api_lever_import(request: Request) -> JSONResponse:
    try:
        payload = LeverRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "Invalid site, company or save flag"}, status_code=400)
    try:
        result = await run_in_threadpool(import_lever, payload)
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=502)


async def api_remote_feed_import(request: Request) -> JSONResponse:
    try:
        payload = RemoteFeedRequest.model_validate(await request.json())
    except ValueError:
        return JSONResponse({"error": "Invalid category, limit or save flag"}, status_code=400)
    try:
        result = await run_in_threadpool(import_remote_feed, payload)
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=502)


async def api_refresh_sources(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        result = await run_in_threadpool(refresh_configured_sources)
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_source_refresh_runs(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        limit = int(request.query_params.get("limit", "20"))
    except ValueError:
        limit = 20
    return JSONResponse(list_source_refresh_runs(limit))


async def api_scheduler_status(request: Request) -> JSONResponse:
    return JSONResponse(scheduler_manager.get_status())


async def api_scheduler_trigger(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    summary = await scheduler_manager.trigger_now()
    record_audit_log(
        action="scheduler.manual_run",
        resource_type="scheduler",
        user_id=user["id"],
        ip_address=request.client.host if request.client else None,
        details={"jobs_saved": summary.get("jobs_saved", 0)},
    )
    return JSONResponse(summary)


async def api_scheduler_configure(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        body = await request.json()
        enabled = body.get("enabled")
        interval_hours = body.get("interval_hours")
        status = scheduler_manager.configure(enabled=enabled, interval_hours=interval_hours)
        return JSONResponse(status)
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_resume_variants(request: Request) -> JSONResponse:
    user = current_user(request)
    candidate_id = request.path_params["candidate_id"]
    if not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    if request.method == "GET":
        return JSONResponse(list_resume_variants(candidate_id))
    try:
        body = await request.json()
        variant = save_resume_variant(
            candidate_id=candidate_id,
            label=str(body.get("label") or ""),
            target_role=str(body.get("target_role") or ""),
            summary=str(body.get("summary") or ""),
            skills=body.get("skills") if isinstance(body.get("skills"), list) else [],
            resume_text=str(body.get("resume_text") or ""),
            is_default=bool(body.get("is_default", False)),
            variant_id=body.get("id"),
        )
        return JSONResponse(variant, status_code=201)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_resume_variant_detail(request: Request) -> JSONResponse:
    user = current_user(request)
    candidate_id = request.path_params["candidate_id"]
    variant_id = request.path_params["variant_id"]
    if not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    deleted = delete_resume_variant(candidate_id, variant_id)
    if not deleted:
        return JSONResponse({"error": "Resume variant not found"}, status_code=404)
    return JSONResponse({"deleted": True, "id": variant_id})


async def api_tailor_resume(request: Request) -> JSONResponse:
    user = current_user(request)
    candidate_id = request.path_params["candidate_id"]
    if not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        body = await request.json()
        job_id = str(body.get("job_id") or "").strip()
        if not job_id:
            return JSONResponse({"error": "job_id is required"}, status_code=400)
        result = tailor_resume_for_job(
            candidate_id=candidate_id,
            job_id=job_id,
            variant_id=body.get("variant_id"),
            language=str(body.get("language") or "fr"),
        )
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=404)


async def api_candidate_recruiter_visibility(request: Request) -> JSONResponse:
    user = current_user(request)
    candidate_id = request.path_params["candidate_id"]
    if not can_access_candidate(user, candidate_id):
        return JSONResponse({"error": "Candidate not found"}, status_code=404)
    try:
        body = await request.json()
        open_to_recruiters = bool(body.get("open_to_recruiters", False))
        result = set_candidate_recruiter_visibility(
            candidate_id=candidate_id,
            open_to_recruiters=open_to_recruiters,
            owner_user_id=user["id"] if user else None,
        )
        record_audit_log(
            action="candidate.visibility_updated",
            resource_type="candidate",
            resource_id=candidate_id,
            user_id=user["id"] if user else None,
            ip_address=request.client.host if request.client else None,
            details={"open_to_recruiters": open_to_recruiters},
        )
        return JSONResponse(result)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


async def api_recruiter_candidates(request: Request) -> JSONResponse:
    keywords = request.query_params.get("keywords")
    country = request.query_params.get("country")
    skill = request.query_params.get("skill")
    return JSONResponse(
        search_discoverable_candidates(keywords=keywords, country=country, skill=skill)
    )


async def api_recruiter_jobs(request: Request) -> JSONResponse:
    user = current_user(request)
    if request.method == "GET":
        return JSONResponse(list_recruiter_jobs(owner_user_id=user["id"] if user else None))
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        body = await request.json()
        job_id = str(body.get("id") or "").strip()
        title = str(body.get("title") or "").strip()
        company = str(body.get("company") or "").strip()
        if not job_id or not title or not company:
            return JSONResponse({"error": "id, title, and company are required"}, status_code=400)
        created = create_recruiter_job(
            job_id=job_id,
            title=title,
            company=company,
            owner_user_id=user["id"],
            country=body.get("country"),
            remote_allowed=bool(body.get("remote_allowed", False)),
            employment_type=body.get("employment_type") or "full-time",
            description=body.get("description"),
            application_url=body.get("application_url"),
            skills=body.get("skills") if isinstance(body.get("skills"), list) else None,
        )
        record_audit_log(
            action="recruiter.job_saved",
            resource_type="job",
            resource_id=job_id,
            user_id=user["id"],
            ip_address=request.client.host if request.client else None,
        )
        return JSONResponse(created, status_code=201)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=403)


async def api_recruiter_export(request: Request) -> Response:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    job_id = request.path_params["job_id"]
    try:
        csv_data = export_job_applicants_ats(job_id=job_id, owner_user_id=user["id"])
        record_audit_log(
            action="recruiter.export_ats",
            resource_type="job",
            resource_id=job_id,
            user_id=user["id"],
            ip_address=request.client.host if request.client else None,
        )
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="ats_{job_id}.csv"'},
        )
    except ValueError as exc:
        status = 403 if "Forbidden" in str(exc) else 404
        return JSONResponse({"error": str(exc)}, status_code=status)


async def api_audit_logs(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    try:
        limit = int(request.query_params.get("limit", "50"))
    except ValueError:
        limit = 50
    return JSONResponse(list_audit_logs(user_id=user["id"], limit=limit))


async def api_check_expired_jobs(request: Request) -> JSONResponse:
    user = current_user(request)
    if not user:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    body = {}
    try:
        body = await request.json()
    except Exception:
        body = {}
    verify_urls = bool(body.get("verify_urls", False))
    limit = int(body.get("limit", 50)) if isinstance(body.get("limit"), int) else 50
    result = await run_in_threadpool(check_expired_jobs, verify_urls, limit)
    return JSONResponse(result)


async def api_duplicate_jobs(request: Request) -> JSONResponse:
    return JSONResponse(find_duplicate_jobs())


@asynccontextmanager
async def lifespan(app: Starlette):
    init_db()
    if not os.getenv("PYTEST_CURRENT_TEST"):
        await scheduler_manager.start(initial_delay_seconds=5.0)
    yield
    await scheduler_manager.stop()


routes = [
    Route("/api/job-alerts/preferences", endpoint=api_job_alert_preferences, methods=["GET", "PUT"]),
    Route("/api/job-alerts/preview", endpoint=api_job_alert_preview, methods=["POST"]),
    Route("/api/job-alerts/run", endpoint=api_job_alert_run, methods=["POST"]),
    Route("/api/job-alerts/history", endpoint=api_job_alert_history, methods=["GET"]),
    Route("/api/job-alerts/action", endpoint=api_job_alert_action, methods=["POST"]),
    Route("/api/messaging/telegram/webhook", endpoint=api_telegram_webhook, methods=["POST"]),
    Route("/api/messaging/whatsapp/webhook", endpoint=api_whatsapp_webhook, methods=["GET", "POST"]),
    Route("/api/messaging/link", endpoint=api_messaging_link, methods=["POST"]),
    Route("/api/messaging/unlink", endpoint=api_messaging_unlink, methods=["POST"]),
    Route("/api/messaging/subscriptions", endpoint=api_messaging_subscriptions, methods=["GET"]),
    Route("/api/messaging/alert", endpoint=api_messaging_alert, methods=["POST"]),
    Route("/api/auth/register", endpoint=api_auth_register, methods=["POST"]),
    Route("/api/auth/login", endpoint=api_auth_login, methods=["POST"]),
    Route("/api/auth/logout", endpoint=api_auth_logout, methods=["POST"]),
    Route("/api/auth/me", endpoint=api_auth_me, methods=["GET"]),
    Route("/api/auth/me", endpoint=api_auth_update, methods=["PATCH"]),
    Route("/api/auth/me", endpoint=api_auth_delete, methods=["DELETE"]),
    Route("/api/auth/password", endpoint=api_auth_change_password, methods=["POST"]),
    Route("/api/applications/pack", endpoint=api_application_pack, methods=["POST"]),
    Route("/api/applications/pack/download", endpoint=api_application_pack, methods=["POST"]),
    Route("/api/applications/save", endpoint=api_save_application, methods=["POST"]),
    Route("/api/sources/greenhouse/import", endpoint=api_greenhouse_import, methods=["POST"]),
    Route("/api/sources/lever/import", endpoint=api_lever_import, methods=["POST"]),
    Route("/api/sources/remote/import", endpoint=api_remote_feed_import, methods=["POST"]),
    Route("/api/sources/refresh", endpoint=api_refresh_sources, methods=["POST"]),
    Route("/api/sources/runs", endpoint=api_source_refresh_runs, methods=["GET"]),
    Route("/api/sources/check-expired", endpoint=api_check_expired_jobs, methods=["POST"]),
    Route("/api/sources/duplicates", endpoint=api_duplicate_jobs, methods=["GET"]),
    Route("/api/audit-logs", endpoint=api_audit_logs, methods=["GET"]),
    Route("/api/recruiter/candidates", endpoint=api_recruiter_candidates, methods=["GET"]),
    Route("/api/recruiter/jobs", endpoint=api_recruiter_jobs, methods=["GET", "POST"]),
    Route("/api/recruiter/jobs/{job_id}/export", endpoint=api_recruiter_export, methods=["GET"]),
    Route("/api/scheduler/status", endpoint=api_scheduler_status, methods=["GET"]),
    Route("/api/scheduler/run", endpoint=api_scheduler_trigger, methods=["POST"]),
    Route("/api/scheduler/config", endpoint=api_scheduler_configure, methods=["POST"]),
    Route("/api/geography", endpoint=api_geography, methods=["GET"]),
    Route("/api/jobs/analyze", endpoint=api_job_analysis, methods=["POST"]),
    Route("/api/job-analyses", endpoint=api_job_analysis, methods=["GET", "POST"]),
    Route("/", endpoint=index, methods=["GET"]),
    Route("/manifest.webmanifest", endpoint=pwa_manifest, methods=["GET"]),
    Route("/sw.js", endpoint=pwa_service_worker, methods=["GET"]),
    Route("/icon.svg", endpoint=pwa_icon, methods=["GET"]),
    Route("/api/jobs", endpoint=api_jobs, methods=["GET", "POST"]),
    Route("/api/jobs/{job_id}", endpoint=api_job_detail, methods=["GET"]),
    Route("/api/candidates", endpoint=api_candidates, methods=["GET", "POST"]),
    Route("/api/candidates/parse-resume", endpoint=api_parse_resume, methods=["POST"]),
    Route("/api/candidates/extract-resume-pdf", endpoint=api_extract_resume_pdf, methods=["POST"]),
    Route("/api/candidates/{candidate_id}", endpoint=api_candidate_detail, methods=["GET"]),
    Route("/api/candidates/{candidate_id}/variants", endpoint=api_resume_variants, methods=["GET", "POST"]),
    Route("/api/candidates/{candidate_id}/variants/{variant_id}", endpoint=api_resume_variant_detail, methods=["DELETE"]),
    Route("/api/candidates/{candidate_id}/tailor", endpoint=api_tailor_resume, methods=["POST"]),
    Route("/api/candidates/{candidate_id}/visibility", endpoint=api_candidate_recruiter_visibility, methods=["POST"]),
    Route("/api/match", endpoint=api_match, methods=["POST"]),
    Route("/api/applications", endpoint=api_applications, methods=["GET", "POST"]),
    Route("/api/applications/export", endpoint=api_applications_export, methods=["GET"]),
    Route("/api/applications/cover-letter", endpoint=api_cover_letter, methods=["POST"]),
    Route("/api/applications/{application_id}", endpoint=api_update_application, methods=["PATCH"]),
    Route("/api/interview/questions", endpoint=api_interview_questions, methods=["POST"]),
    Route("/api/interview/checklist", endpoint=api_interview_checklist, methods=["POST"]),
    Route("/api/interview/evaluate", endpoint=api_interview_evaluate, methods=["POST"]),
    Route("/api/interview/simulations", endpoint=api_interview_simulations, methods=["GET"]),
    Route("/api/learning/plan", endpoint=api_learning_plan, methods=["POST"]),
    Route("/api/learning/complete-skill", endpoint=api_complete_skill, methods=["POST"]),
    Route("/api/copilot/chat", endpoint=api_copilot_chat, methods=["POST"]),
    Mount("/static", app=StaticFiles(directory=str(STATIC_DIR)), name="static"),
    Mount("/assets", app=StaticFiles(directory=str(STATIC_DIR / "assets")), name="assets"),
]

app = Starlette(
    routes=routes,
    lifespan=lifespan,
    middleware=[Middleware(SecurityMiddleware)],
)


def run_web_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Launch the Web Dashboard server."""
    import uvicorn
    init_db()
    seed_demo_data()
    print(f"JobPilot Africa Dashboard: http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_web_server()
