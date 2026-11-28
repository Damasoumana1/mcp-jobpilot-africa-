from __future__ import annotations

from datetime import datetime

from jobpilot.database.connection import get_connection

CURATED_RESOURCES: dict[str, dict] = {
    "python": {
        "category": "Backend",
        "project_fr": "Développer une CLI de calcul de taxes et conversion multi-devises (FCFA, NGN, KES, USD)",
        "project_en": "Build a multi-currency tax and payroll calculator CLI (FCFA, NGN, KES, USD)",
        "resources": [
            {
                "title": "Tutoriel Officiel Python (FR/EN)",
                "url": "https://docs.python.org/3/tutorial/",
                "provider": "Python Software Foundation",
                "type": "doc",
                "is_free": True,
                "description": "Guide de référence complet pour maîtriser la syntaxe et la bibliothèque standard.",
            },
            {
                "title": "Real Python - Parcours Débutant & Intermédiaire",
                "url": "https://realpython.com/",
                "provider": "Real Python",
                "type": "tutorial",
                "is_free": True,
                "description": "Tutoriels pratiques orientés code propre et bonnes pratiques professionnelles.",
            },
        ],
    },
    "fastapi": {
        "category": "Backend",
        "project_fr": "Créer une API REST de micro-crédit avec validation Pydantic et base SQLite",
        "project_en": "Build a micro-credit REST API with Pydantic validation and SQLite persistence",
        "resources": [
            {
                "title": "FastAPI Official Tutorial",
                "url": "https://fastapi.tiangolo.com/tutorial/",
                "provider": "Tiangolo",
                "type": "doc",
                "is_free": True,
                "description": "Documentation interactive pas-à-pas avec Swagger UI intégré.",
            },
            {
                "title": "FastAPI Course for Beginners",
                "url": "https://www.freecodecamp.org/news/fastapi-quickstart/",
                "provider": "freeCodeCamp",
                "type": "tutorial",
                "is_free": True,
                "description": "Cours complet en accès libre pour structurer une application de production.",
            },
        ],
    },
    "rag": {
        "category": "Artificial Intelligence",
        "project_fr": "Moteur de recherche sémantique RAG sur les textes juridiques de l'OHADA",
        "project_en": "Semantic RAG document assistant indexing African legal or economic texts",
        "resources": [
            {
                "title": "LangChain & RAG Fundamentals",
                "url": "https://python.langchain.com/docs/tutorials/rag/",
                "provider": "LangChain",
                "type": "doc",
                "is_free": True,
                "description": "Guide officiel d'architecture de récupération et génération augmentée.",
            },
            {
                "title": "Hugging Face Open Source RAG Course",
                "url": "https://huggingface.co/learn",
                "provider": "Hugging Face",
                "type": "course",
                "is_free": True,
                "description": "Apprentissage des modèles d'embedding et de la recherche vectorielle.",
            },
        ],
    },
    "langgraph": {
        "category": "Artificial Intelligence",
        "project_fr": "Agent autonome avec boucle de réflexion et validation humaine (Human-in-the-loop)",
        "project_en": "Autonomous agent workflow with decision cycles and human-in-the-loop validation",
        "resources": [
            {
                "title": "LangGraph Academy",
                "url": "https://academy.langchain.com/",
                "provider": "LangChain",
                "type": "course",
                "is_free": True,
                "description": "Parcours complet pour orchestrer des agents conversationnels cycliques et robustes.",
            },
            {
                "title": "LangGraph Quickstart Documentation",
                "url": "https://langchain-ai.github.io/langgraph/",
                "provider": "LangGraph Docs",
                "type": "doc",
                "is_free": True,
                "description": "Exemples concrets de state management et de persistance multi-tours.",
            },
        ],
    },
    "qdrant": {
        "category": "Data & Search",
        "project_fr": "Index vectoriel pour la recommandation d'offres d'emploi par similarité cosinus",
        "project_en": "Vector index for candidate-to-job matching using cosine similarity",
        "resources": [
            {
                "title": "Qdrant Bootcamp & Getting Started",
                "url": "https://qdrant.tech/documentation/quickstart/",
                "provider": "Qdrant",
                "type": "doc",
                "is_free": True,
                "description": "Prise en main de la base vectorielle open-source haute performance.",
            },
        ],
    },
    "sql": {
        "category": "Database",
        "project_fr": "Conception d'un schéma relationnel e-commerce avec requêtes analytiques de ventes",
        "project_en": "Relational schema design and analytical revenue queries for an e-commerce platform",
        "resources": [
            {
                "title": "SQLBolt - Leçons Interactives SQL",
                "url": "https://sqlbolt.com/",
                "provider": "SQLBolt",
                "type": "tutorial",
                "is_free": True,
                "description": "Exercices interactifs dans le navigateur de SELECT, JOIN et agrégations.",
            },
            {
                "title": "PostgreSQL Tutorial",
                "url": "https://www.postgresqltutorial.com/",
                "provider": "PostgreSQL Tutorial",
                "type": "tutorial",
                "is_free": True,
                "description": "Guide exhaustif sur l'indexation, les transactions ACID et les performances.",
            },
        ],
    },
    "docker": {
        "category": "DevOps",
        "project_fr": "Conteneurisation d'un backend FastAPI et base SQLite avec docker-compose multi-stage",
        "project_en": "Containerize a FastAPI backend with multi-stage Dockerfile and docker-compose",
        "resources": [
            {
                "title": "Docker Curriculum",
                "url": "https://docker-curriculum.com/",
                "provider": "Prakhar Srivastav",
                "type": "tutorial",
                "is_free": True,
                "description": "Guide pratique pour maîtriser les conteneurs, volumes et réseaux Docker.",
            },
        ],
    },
    "react": {
        "category": "Frontend",
        "project_fr": "Dashboard interactif avec filtres multi-critères, pagination et mode sombre",
        "project_en": "Interactive dashboard with dynamic filtering, pagination and dark mode",
        "resources": [
            {
                "title": "React.dev Quick Start",
                "url": "https://react.dev/learn",
                "provider": "React Team",
                "type": "doc",
                "is_free": True,
                "description": "Documentation officielle moderne basée sur les composants fonctions et hooks.",
            },
        ],
    },
    "typescript": {
        "category": "Frontend",
        "project_fr": "Typage strict d'un client API avec interfaces Pydantic et gestion défensive d'erreurs",
        "project_en": "Strict typing of an API client matching Pydantic schemas with defensive error handling",
        "resources": [
            {
                "title": "TypeScript Handbook",
                "url": "https://www.typescriptlang.org/docs/handbook/intro.html",
                "provider": "Microsoft",
                "type": "doc",
                "is_free": True,
                "description": "Guide officiel de référence des types, génériques et utilitaires TypeScript.",
            },
        ],
    },
    "communication": {
        "category": "Soft Skills",
        "project_fr": "Préparation de 3 fiches de synthèse STAR adaptées aux entretiens en télétravail",
        "project_en": "Write 3 structured STAR story cards optimized for remote tech interviews",
        "resources": [
            {
                "title": "Guide Pratique de la Méthode STAR",
                "url": "https://fr.wikipedia.org/wiki/M%C3%A9thode_STAR",
                "provider": "JobPilot Guides",
                "type": "doc",
                "is_free": True,
                "description": "Structuration optimale des réponses d'entretien : Situation, Tâche, Action, Résultat.",
            },
        ],
    },
}


def _get_skill_info(skill_name: str, is_fr: bool) -> dict:
    key = skill_name.strip().lower()
    if key in CURATED_RESOURCES:
        info = CURATED_RESOURCES[key]
        return {
            "category": info["category"],
            "project_idea": info["project_fr"] if is_fr else info["project_en"],
            "resources": info["resources"],
        }
    return {
        "category": "Technical",
        "project_idea": (
            f"Développer un projet de démonstration pratique intégrant {skill_name}"
            if is_fr
            else f"Build a practical demonstration project showcasing {skill_name}"
        ),
        "resources": [
            {
                "title": f"Documentation officielle & guides {skill_name}",
                "url": f"https://devdocs.io/#q={skill_name.lower()}",
                "provider": "DevDocs",
                "type": "doc",
                "is_free": True,
                "description": f"Documentation et références interactives sur {skill_name}.",
            }
        ],
    }


def generate_learning_plan(
    candidate_id: str,
    job_id: str | None = None,
    language: str = "fr",
) -> dict:
    """Generate a personalized, actionable learning plan to bridge skill gaps."""
    conn = get_connection()
    try:
        candidate = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")

        # Candidate current skills
        cand_skill_rows = conn.execute(
            """
            SELECT s.name
            FROM candidate_skills cs
            JOIN skills s ON s.id = cs.skill_id
            WHERE cs.candidate_id = ?
            """,
            (candidate_id,),
        ).fetchall()
        candidate_skills = {r["name"].lower() for r in cand_skill_rows}

        target_role = "Tech Developer"
        target_company = None
        missing_skills: list[str] = []

        if job_id:
            job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if not job:
                raise ValueError(f"Job '{job_id}' not found")
            target_role = job["title"]
            target_company = job["company"]

            job_skill_rows = conn.execute(
                """
                SELECT s.name
                FROM job_skills js
                JOIN skills s ON s.id = js.skill_id
                WHERE js.job_id = ?
                """,
                (job_id,),
            ).fetchall()
            for r in job_skill_rows:
                if r["name"].lower() not in candidate_skills:
                    missing_skills.append(r["name"])
        else:
            # Pick top skills from jobs catalogue that the candidate does not have
            top_skills = conn.execute(
                """
                SELECT s.name, COUNT(js.job_id) AS cnt
                FROM skills s
                JOIN job_skills js ON js.skill_id = s.id
                GROUP BY s.id
                ORDER BY cnt DESC
                LIMIT 15
                """
            ).fetchall()
            for r in top_skills:
                if r["name"].lower() not in candidate_skills:
                    missing_skills.append(r["name"])
                    if len(missing_skills) >= 5:
                        break

        if not missing_skills:
            # If no gaps, propose advanced mastery skills
            fallback_options = ["LangGraph", "Docker", "Qdrant", "Communication"]
            for opt in fallback_options:
                if opt.lower() not in candidate_skills:
                    missing_skills.append(opt)
            if not missing_skills:
                missing_skills = ["FastAPI", "Docker"]

        is_fr = language.lower().startswith("fr")
        skills_detail = []
        for skill in missing_skills:
            info = _get_skill_info(skill, is_fr)
            skills_detail.append({
                "skill": skill,
                "category": info["category"],
                "priority": "critical" if len(skills_detail) < 2 else "recommended",
                "estimated_weeks": 1,
                "project_idea": info["project_idea"],
                "resources": info["resources"],
            })

        # 4-Week Milestone Roadmap
        primary_skill = missing_skills[0] if missing_skills else "Python"
        secondary_skill = missing_skills[1] if len(missing_skills) > 1 else primary_skill

        if is_fr:
            milestones = [
                {
                    "week": 1,
                    "title": "Fondations & Concepts Clés",
                    "description": f"Assimiler les principes de base et installer l'environnement de développement pour {primary_skill}.",
                    "skills": [primary_skill],
                    "tasks": [
                        f"Lire la documentation officielle de {primary_skill}",
                        "Écrire des scripts de test et valider la syntaxe",
                        "Configurer un dépôt Git avec README clair",
                    ],
                },
                {
                    "week": 2,
                    "title": "Pratique Guidée & Projets",
                    "description": f"Développer un projet concret illustrant l'utilisation de {primary_skill} et {secondary_skill}.",
                    "skills": [primary_skill, secondary_skill],
                    "tasks": [
                        skills_detail[0]["project_idea"],
                        "Intégrer la gestion des erreurs et des logs",
                        "Valider le bon fonctionnement sur des données réelles",
                    ],
                },
                {
                    "week": 3,
                    "title": "Architecture, Tests & Bonnes Pratiques",
                    "description": "Structurer le code selon les standards industriels et automatiser les tests.",
                    "skills": missing_skills[:3],
                    "tasks": [
                        "Rédiger des tests unitaires avec pytest",
                        "Documenter les endpoints ou interfaces du projet",
                        "Conteneuriser ou optimiser les performances",
                    ],
                },
                {
                    "week": 4,
                    "title": "Portfolio & Préparation d'Entretien",
                    "description": "Mettre en valeur le projet réalisé et préparer les réponses aux questions techniques.",
                    "skills": missing_skills,
                    "tasks": [
                        "Publier le projet sur GitHub avec une démo vidéo ou captures",
                        "Préparer un pitch STAR de 2 minutes sur les défis techniques résolus",
                        "Mettre à jour son profil JobPilot et relancer le calcul de matching",
                    ],
                },
            ]
            summary = (
                f"Plan personnalisé en 4 semaines pour acquérir {len(missing_skills)} compétences clés "
                f"({', '.join(missing_skills)}) et maximiser votre score pour le poste de {target_role}."
            )
        else:
            milestones = [
                {
                    "week": 1,
                    "title": "Foundations & Core Concepts",
                    "description": f"Grasp core fundamentals and set up local tooling for {primary_skill}.",
                    "skills": [primary_skill],
                    "tasks": [
                        f"Read official documentation and quickstart for {primary_skill}",
                        "Implement foundational scripts and check syntax",
                        "Set up a dedicated Git repository with an informative README",
                    ],
                },
                {
                    "week": 2,
                    "title": "Hands-On Practical Implementation",
                    "description": f"Build a practical project utilizing {primary_skill} and {secondary_skill}.",
                    "skills": [primary_skill, secondary_skill],
                    "tasks": [
                        skills_detail[0]["project_idea"],
                        "Implement error handling and diagnostic logging",
                        "Verify edge cases against realistic test inputs",
                    ],
                },
                {
                    "week": 3,
                    "title": "Clean Architecture & Testing",
                    "description": "Enforce industry coding conventions and automated test coverage.",
                    "skills": missing_skills[:3],
                    "tasks": [
                        "Write unit tests with pytest",
                        "Document API endpoints and architecture decisions",
                        "Package or optimize execution performance",
                    ],
                },
                {
                    "week": 4,
                    "title": "Portfolio Delivery & Interview Pitch",
                    "description": "Showcase your deliverable and practice articulating your technical decisions.",
                    "skills": missing_skills,
                    "tasks": [
                        "Publish the repository to GitHub with demo screenshots",
                        "Prepare a 2-minute STAR pitch covering technical hurdles solved",
                        "Update your JobPilot profile and refresh matching scores",
                    ],
                },
            ]
            summary = (
                f"Personalized 4-week learning roadmap covering {len(missing_skills)} target skills "
                f"({', '.join(missing_skills)}) to maximize your matching for {target_role}."
            )

        return {
            "candidate_id": candidate_id,
            "job_id": job_id,
            "target_role": target_role,
            "target_company": target_company,
            "missing_skills": missing_skills,
            "skills_detail": skills_detail,
            "milestones": milestones,
            "summary": summary,
            "created_at": datetime.utcnow().isoformat(),
        }
    finally:
        conn.close()


def mark_skill_acquired(
    candidate_id: str,
    skill_name: str,
    level: str = "Intermediate",
    years_experience: float = 0.5,
) -> dict:
    """Mark a skill as acquired by adding it to the candidate's verified profile."""
    conn = get_connection()
    try:
        clean_name = skill_name.strip()
        if not clean_name:
            raise ValueError("Skill name cannot be empty")

        candidate = conn.execute("SELECT id FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
        if not candidate:
            raise ValueError(f"Candidate '{candidate_id}' not found")

        # Get or create skill in skills table
        skill = conn.execute("SELECT id FROM skills WHERE LOWER(name) = LOWER(?)", (clean_name,)).fetchone()
        if skill:
            skill_id = skill["id"]
        else:
            category = CURATED_RESOURCES.get(clean_name.lower(), {}).get("category", "Technical")
            cursor = conn.execute(
                "INSERT INTO skills (name, category) VALUES (?, ?)",
                (clean_name, category),
            )
            skill_id = cursor.lastrowid

        # Insert or replace in candidate_skills
        conn.execute(
            """
            INSERT INTO candidate_skills (candidate_id, skill_id, level, years_experience)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(candidate_id, skill_id) DO UPDATE SET
                level = excluded.level,
                years_experience = MAX(candidate_skills.years_experience, excluded.years_experience)
            """,
            (candidate_id, skill_id, level, years_experience),
        )
        conn.commit()

        # Retrieve all candidate skills now
        all_skills = conn.execute(
            """
            SELECT s.name
            FROM candidate_skills cs
            JOIN skills s ON s.id = cs.skill_id
            WHERE cs.candidate_id = ?
            ORDER BY s.name ASC
            """,
            (candidate_id,),
        ).fetchall()

        return {
            "candidate_id": candidate_id,
            "skill": clean_name,
            "level": level,
            "status": "acquired",
            "skills": [r["name"] for r in all_skills],
            "updated_at": datetime.utcnow().isoformat(),
        }
    finally:
        conn.close()
