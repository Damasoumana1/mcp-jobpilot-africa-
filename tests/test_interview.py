from __future__ import annotations

import pytest

from jobpilot.models.interview import AnswerEvaluation, ChecklistItem
from jobpilot.services.interview_service import (
    evaluate_interview_answer,
    generate_interview_questions,
    get_application_checklist,
    list_interview_simulations,
    save_interview_simulation,
)
from jobpilot.tools.interview_tools import (
    evaluate_interview_answer_tool,
    generate_interview_questions_tool,
    get_application_checklist_tool,
)


def test_generate_interview_questions():
    questions = generate_interview_questions("DAMA-001", "JOB-001", number=5)
    assert len(questions) == 5
    assert any("experience" in q.lower() or "why" in q.lower() for q in questions)


def test_get_application_checklist():
    checklist = get_application_checklist("DAMA-001", "JOB-001")
    assert len(checklist) >= 3
    assert all("task" in item and "priority" in item for item in checklist)


def test_interview_tools():
    questions = generate_interview_questions_tool("DAMA-001", "JOB-001", number=4)
    assert len(questions) == 4

    checklist = get_application_checklist_tool("DAMA-001", "JOB-001")
    assert len(checklist) >= 3
    assert isinstance(checklist[0], ChecklistItem)
    assert checklist[0].task != ""


def test_interview_invalid_ids():
    with pytest.raises(ValueError, match="Candidate 'UNKNOWN' not found"):
        generate_interview_questions("UNKNOWN", "JOB-001")

    with pytest.raises(ValueError, match="Job 'UNKNOWN' not found"):
        get_application_checklist("DAMA-001", "UNKNOWN")


def test_evaluate_interview_answer_french_star():
    answer = (
        "Dans mon précédent projet de fin d'études chez AfrikaLabs, notre mission était de construire "
        "une API de recherche documentaire rapide. J'ai développé et déployé une architecture RAG avec Python "
        "et FastAPI, en intégrant des tests automatisés avec pytest. Le résultat a été une réduction du temps de réponse de 40% "
        "et une solution livrée avec succès à l'équipe."
    )
    res = evaluate_interview_answer(
        candidate_id="DAMA-001",
        job_id="JOB-001",
        question="Parlez-nous d'un défi technique avec RAG et FastAPI.",
        answer=answer,
        language="fr",
    )
    assert res["score"] >= 70
    assert res["star_breakdown"]["situation"] is True
    assert res["star_breakdown"]["task"] is True
    assert res["star_breakdown"]["action"] is True
    assert res["star_breakdown"]["result"] is True
    assert len(res["strengths"]) >= 2
    assert "model_answer" in res


def test_evaluate_interview_answer_english():
    answer = (
        "In a recent project at university, we needed to optimize vector search latency for large documents. "
        "My task was to improve the retrieval accuracy without overloading our SQLite database. "
        "I implemented hybrid search combining keyword filters and cosine similarity in Python. "
        "As a result, we improved precision by 30% and delivered the MVP on schedule."
    )
    res = evaluate_interview_answer(
        candidate_id="DAMA-001",
        job_id="JOB-001",
        question="Describe a time you solved an optimization challenge.",
        answer=answer,
        language="en",
    )
    assert res["score"] >= 70
    assert res["star_score"] == 100
    assert res["clarity_score"] >= 70


def test_save_and_list_interview_simulations():
    eval_data = {
        "score": 85,
        "star_score": 100,
        "relevance_score": 80,
        "clarity_score": 85,
        "feedback": "Excellente réponse structurée.",
        "strengths": ["Structure STAR maîtrisée"],
        "improvements": ["Préciser les métriques de monitoring"],
        "model_answer": "Exemple de réponse type...",
    }
    saved = save_interview_simulation(
        candidate_id="DAMA-001",
        job_id="JOB-001",
        question="Question test",
        answer="Réponse test avec des détails concrets",
        evaluation=eval_data,
    )
    assert saved["id"].startswith("SIM-")

    sims = list_interview_simulations("DAMA-001")
    assert len(sims) >= 1
    latest = next(s for s in sims if s["id"] == saved["id"])
    assert latest["score"] == 85
    assert latest["job_id"] == "JOB-001"
    assert latest["strengths"] == ["Structure STAR maîtrisée"]


def test_evaluate_interview_answer_tool():
    answer = "J'ai utilisé Python et SQL dans mon projet pour optimiser les requêtes."
    res = evaluate_interview_answer_tool(
        candidate_id="DAMA-001",
        job_id="JOB-001",
        question="Quelle est votre maîtrise de SQL ?",
        answer=answer,
        language="fr",
    )
    assert isinstance(res, AnswerEvaluation)
    assert res.score >= 30
