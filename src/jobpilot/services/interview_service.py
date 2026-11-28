from __future__ import annotations

import json
import re
import uuid
from datetime import datetime

from jobpilot.database.connection import get_connection


def generate_interview_questions(
    candidate_id: str, job_id: str, question_type: str = "mixed", number: int = 8
) -> list[str]:
    """Generate interview questions based on the candidate profile and job requirements."""
    conn = get_connection()
    try:
        candidate = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")
        job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job:
            raise ValueError(f"Job '{job_id}' not found")

        skill_rows = conn.execute(
            """
            SELECT s.name
            FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
            WHERE js.job_id = ?
            """,
            (job_id,),
        ).fetchall()

        skills = [row["name"] for row in skill_rows]
        base_questions = [
            f"Can you explain your experience with {skill}?" for skill in skills[:4]
        ]

        base_questions.append(f"Why are you interested in working at {job['company']}?")
        base_questions.append(f"How would you approach a project involving {job['title']} in a real-world setting?")
        base_questions.append(f"Tell us about your background in {candidate['education'] or 'your studies'}.")
        base_questions.append("What is one project you are most proud of and why?")

        base_questions.extend([
            "Describe a time you solved a technical challenge with a clear process.",
            "What would you do if a deadline was moving quickly while requirements were still unclear?",
            "How do you prioritize learning when working on a new technology stack?",
            "What questions do you have about this role and the team?",
        ])

        return base_questions[:number]
    finally:
        conn.close()


def get_application_checklist(candidate_id: str, job_id: str) -> list[dict]:
    """Return a checklist of tasks for a job application."""
    conn = get_connection()
    try:
        job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job:
            raise ValueError(f"Job '{job_id}' not found")
        candidate = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")

        tasks = [
            {"task": "Prepare a two-minute introduction", "priority": "high", "completed": False},
            {"task": f"Review your {job['title']} experience and examples", "priority": "high", "completed": False},
            {"task": "Prepare your strongest project demonstrations", "priority": "high", "completed": False},
            {"task": "Review the skills required for this role and identify gaps", "priority": "medium", "completed": False},
            {"task": f"Confirm your availability date: {candidate['availability_date']}" if candidate['availability_date'] else "Set your availability date", "priority": "medium", "completed": False},
        ]
        return tasks
    finally:
        conn.close()


def evaluate_interview_answer(
    candidate_id: str,
    job_id: str,
    question: str,
    answer: str,
    language: str = "fr",
) -> dict:
    """Evaluate a candidate's response to an interview question using the STAR method and role criteria."""
    conn = get_connection()
    try:
        candidate = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")
        job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job:
            raise ValueError(f"Job '{job_id}' not found")

        skill_rows = conn.execute(
            """
            SELECT s.name
            FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
            WHERE js.job_id = ?
            """,
            (job_id,),
        ).fetchall()
        job_skills = [row["name"] for row in skill_rows]

        clean_answer = answer.strip()
        lower_ans = clean_answer.lower()
        is_fr = language.lower().startswith("fr")

        # 1. STAR Element Detection
        star_markers_fr = {
            "situation": ["contexte", "projet", "situation", "lorsque", "quand", "dans mon rôle", "chez", "dans le cadre", "entreprise", "auparavant", "pendant"],
            "task": ["mission", "objectif", "tâche", "défi", "devoir", "fallait", "problème", "besoin", "responsabilité", "enjeu", "demande"],
            "action": ["j'ai", "implémenté", "développé", "conçu", "utilisé", "mis en place", "résolu", "refactorisé", "créé", "choisi", "analysé", "configuré", "testé", "adopté"],
            "result": ["résultat", "impact", "permis de", "amélioré", "succès", "livré", "réduit", "augmenté", "gain", "performances", "finalement", "%", "efficace", "bénéfice"],
        }
        star_markers_en = {
            "situation": ["context", "project", "situation", "when", "at my", "during", "company", "in my previous", "in a scenario", "background"],
            "task": ["task", "objective", "goal", "challenge", "had to", "needed to", "responsible for", "requirement", "problem", "mission"],
            "action": ["i built", "i implemented", "i designed", "i developed", "i created", "i used", "i solved", "i refactored", "i initiated", "we decided", "i configured", "i tested"],
            "result": ["result", "impact", "improved", "allowed", "success", "delivered", "reduced", "increased", "outcome", "finally", "%", "saved", "achieved"],
        }

        markers = star_markers_fr if is_fr else star_markers_en
        star_breakdown = {
            dim: any(m in lower_ans for m in wordlist)
            for dim, wordlist in markers.items()
        }

        # STAR Score (0-100)
        found_count = sum(1 for v in star_breakdown.values() if v)
        star_score = min(100, found_count * 25)

        # 2. Relevance Score (0-100)
        # Check skill mentions or tech vocabulary
        mentioned_skills = [s for s in job_skills if s.lower() in lower_ans]
        role_words = [w.lower() for w in job["title"].split() if len(w) > 3]
        role_mentions = [w for w in role_words if w in lower_ans]

        relevance_score = 40  # base
        if mentioned_skills:
            relevance_score += min(35, len(mentioned_skills) * 15)
        if role_mentions:
            relevance_score += min(15, len(role_mentions) * 10)
        if len(clean_answer.split()) >= 30:
            relevance_score += 10
        relevance_score = min(100, relevance_score)

        # 3. Clarity & Structure Score (0-100)
        words = clean_answer.split()
        word_count = len(words)
        if word_count < 15:
            clarity_score = 30
        elif word_count < 35:
            clarity_score = 60
        elif word_count <= 250:
            clarity_score = 85
        else:
            clarity_score = 75  # slightly verbose

        # Bonus for punctuation and paragraphing
        if "." in clean_answer or "!" in clean_answer or "?" in clean_answer:
            clarity_score = min(100, clarity_score + 10)

        # Overall composite score
        overall_score = round(star_score * 0.40 + relevance_score * 0.35 + clarity_score * 0.25)
        overall_score = max(10, min(98, overall_score))

        # Strengths & Improvements
        strengths = []
        improvements = []

        if is_fr:
            if star_breakdown["situation"]:
                strengths.append("Contexte initial bien posé (Situation explicite)")
            else:
                improvements.append("Décrivez brièvement le contexte ou le projet initial (Situation)")

            if star_breakdown["task"]:
                strengths.append("Défi et objectif clairement formulés (Tâche)")
            else:
                improvements.append("Précisez l'objectif ou le problème technique spécifique que vous deviez résoudre (Tâche)")

            if star_breakdown["action"]:
                strengths.append("Actions techniques concrètes détaillées avec précision (Action)")
            else:
                improvements.append("Détaillez vos choix d'architecture ou les technologies que vous avez personnellement manipulées (Action)")

            if star_breakdown["result"]:
                strengths.append("Impact final ou valeur ajoutée mis en évidence (Résultat)")
            else:
                improvements.append("Concluez par un résultat chiffré ou l'impact tangible sur le projet/l'équipe (Résultat)")

            if mentioned_skills:
                strengths.append(f"Compétences clés du poste citées : {', '.join(mentioned_skills)}")
            elif job_skills:
                improvements.append(f"Valorisez votre maîtrise des outils du poste : {', '.join(job_skills[:3])}")

            feedback = (
                f"Votre réponse obtient un score global de {overall_score}/100. "
                + (
                    "Elle respecte la structure STAR et apporte des arguments tangibles."
                    if overall_score >= 70
                    else "Elle contient de bons éléments mais gagnerait à être plus structurée avec la méthode STAR."
                )
            )

            primary_skill = job_skills[0] if job_skills else "technologies modernes"
            model_answer = (
                f"[Situation] Dans mon précédent projet académique/professionnel, "
                f"notre équipe devait concevoir une solution pour {job['title']} chez un client.\n"
                f"[Tâche] Ma mission consistait à résoudre des défis de performance en intégrant {primary_skill} "
                f"tout en assurant une disponibilité optimale.\n"
                f"[Action] J'ai mis en place une architecture modulaire, écrit des tests automatisés et documenté l'API.\n"
                f"[Résultat] Cette démarche a permis de réduire le temps de traitement de 30% et de livrer la solution avec succès."
            )
        else:
            if star_breakdown["situation"]:
                strengths.append("Clear context provided (Situation)")
            else:
                improvements.append("Set the stage by outlining the context or project (Situation)")

            if star_breakdown["task"]:
                strengths.append("Specific goal or challenge clearly identified (Task)")
            else:
                improvements.append("Clarify the exact problem or responsibility you held (Task)")

            if star_breakdown["action"]:
                strengths.append("Tangible technical steps described in detail (Action)")
            else:
                improvements.append("Walk through the specific tools and actions you took (Action)")

            if star_breakdown["result"]:
                strengths.append("Measurable outcome or positive impact highlighted (Result)")
            else:
                improvements.append("Quantify the final result or positive outcome achieved (Result)")

            if mentioned_skills:
                strengths.append(f"Relevant required skills mentioned: {', '.join(mentioned_skills)}")
            elif job_skills:
                improvements.append(f"Mention hands-on experience with key stack items: {', '.join(job_skills[:3])}")

            feedback = (
                f"Your answer scored {overall_score}/100. "
                + (
                    "It follows the STAR structure effectively with solid technical substance."
                    if overall_score >= 70
                    else "It provides a good start, but following the STAR format more closely will make it much stronger."
                )
            )

            primary_skill = job_skills[0] if job_skills else "relevant stack technologies"
            model_answer = (
                f"[Situation] In a recent project related to {job['title']}, "
                f"our team needed to deliver a scalable component.\n"
                f"[Task] My goal was to leverage {primary_skill} to solve performance bottlenecks under strict deadlines.\n"
                f"[Action] I designed a clean architecture, authored automated tests, and collaborated closely with peers.\n"
                f"[Result] We successfully reduced latency by 35% and received praise from stakeholders for maintainability."
            )

        return {
            "score": overall_score,
            "star_score": star_score,
            "relevance_score": relevance_score,
            "clarity_score": clarity_score,
            "star_breakdown": star_breakdown,
            "feedback": feedback,
            "strengths": strengths,
            "improvements": improvements,
            "model_answer": model_answer,
        }
    finally:
        conn.close()


def save_interview_simulation(
    candidate_id: str,
    job_id: str,
    question: str,
    answer: str,
    evaluation: dict,
) -> dict:
    """Save an interview simulation and its structured evaluation in the database."""
    conn = get_connection()
    try:
        sim_id = f"SIM-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.utcnow().isoformat()
        conn.execute(
            """
            INSERT INTO interview_simulations (
                id, candidate_id, job_id, question, answer,
                score, star_score, relevance_score, clarity_score,
                feedback, strengths, improvements, model_answer, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sim_id,
                candidate_id,
                job_id,
                question,
                answer,
                int(evaluation.get("score", 0)),
                int(evaluation.get("star_score", 0)),
                int(evaluation.get("relevance_score", 0)),
                int(evaluation.get("clarity_score", 0)),
                str(evaluation.get("feedback", "")),
                json.dumps(evaluation.get("strengths", [])),
                json.dumps(evaluation.get("improvements", [])),
                str(evaluation.get("model_answer", "")),
                now,
            ),
        )
        conn.commit()
        return {
            "id": sim_id,
            "candidate_id": candidate_id,
            "job_id": job_id,
            "question": question,
            "answer": answer,
            "score": evaluation.get("score", 0),
            "created_at": now,
        }
    finally:
        conn.close()


def list_interview_simulations(candidate_id: str, limit: int = 20) -> list[dict]:
    """Retrieve past interview simulations for a candidate."""
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT s.*, j.title AS job_title, j.company AS job_company
            FROM interview_simulations s
            LEFT JOIN jobs j ON j.id = s.job_id
            WHERE s.candidate_id = ?
            ORDER BY s.created_at DESC
            LIMIT ?
            """,
            (candidate_id, limit),
        ).fetchall()

        results = []
        for r in rows:
            results.append({
                "id": r["id"],
                "candidate_id": r["candidate_id"],
                "job_id": r["job_id"],
                "job_title": r["job_title"],
                "job_company": r["job_company"],
                "question": r["question"],
                "answer": r["answer"],
                "score": r["score"],
                "star_score": r["star_score"],
                "relevance_score": r["relevance_score"],
                "clarity_score": r["clarity_score"],
                "feedback": r["feedback"],
                "strengths": json.loads(r["strengths"]) if r["strengths"] else [],
                "improvements": json.loads(r["improvements"]) if r["improvements"] else [],
                "model_answer": r["model_answer"],
                "created_at": r["created_at"],
            })
        return results
    finally:
        conn.close()
