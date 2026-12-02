# 📊 Rapport d'Avancement Global • JobPilot Africa
**Date de mise à jour** : 2 Décembre 2026
**Auteur & Maintainer** : Soumana Dama ([@Damasoumana1](https://github.com/Damasoumana1))  
**Dépôt GitHub** : [github.com/Damasoumana1/mcp-jobpilot-africa-](https://github.com/Damasoumana1/mcp-jobpilot-africa-)  
**Licence** : Open Source MIT  

---

## État actuel — 2 décembre 2026

### Complété — Roadmap Production & Expansion Continentale

- **34 outils MCP opérationnels** enregistrés sur FastMCP et couverts par les tests.
- **PWA Installable & Mode Hors-Ligne (Chantier 13)** :
  - Manifeste PWA (`manifest.webmanifest`), icône vectorielle (`icon.svg`) et Service Worker (`sw.js`) servis à la racine de Starlette.
  - Mise en cache offline sécurisée du shell applicatif et des catalogues publics (`/api/jobs`, `/api/geography`) + bannière hors-ligne et bouton d'installation PWA.
- **CV Multiples & Adaptation Ciblée (Chantier 7)** :
  - Gestion de variantes de CV (`candidate_resume_variants`) sans écrasement du profil de base.
  - Adaptation ciblée à une offre (`tailor_resume_for_job`) avec tri des compétences, mots-clés ATS manquants et diff Avant/Après.
  - Nouveaux outils MCP : `list_resume_variants`, `save_resume_variant`, `tailor_resume_for_job`.
- **Sécurité Production : Rate Limiting, Audit & En-têtes HTTP (Chantier 3)** :
  - `SecurityMiddleware` appliquant les en-têtes `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` et un limiteur de débit par fenêtre glissante (`429`).
  - Journal d'audit SQLite (`audit_logs`) et endpoint `GET /api/audit-logs`.
- **Espace Recruteur & Gestion des Talents Opt-in (Chantier 11)** :
  - Recherche de talents strictement limitée aux candidats ayant activé `open_to_recruiters = 1` (`search_talent_pool` / `RecruiterTab.tsx`).
  - Publication d'offres entreprise et export CSV ATS (`GET /api/recruiter/jobs/{id}/export`).
- **Multilingue Continental & Qualité Catalogue (Chantiers 14 & 4)** :
  - Support de 4 langues dans l'interface : **Français (FR)**, **Anglais (EN)**, **Portugais (PT)** et **Arabe (AR)** avec mode RTL automatique.
  - Détection des offres expirées (`check_expired_jobs`) et déduplication multi-sources (`find_duplicate_jobs`).
- **Moteur de Recherche & Scraping 100% Autonome (Background Scheduler)** :
  - **Planificateur d'arrière-plan autonome** (`AutonomousScheduler`) intégré au cycle de vie du serveur web (`lifespan`), exécutant automatiquement des cycles de découverte sans aucune intervention humaine.
  - Ingestion combinée et résiliente des portails Greenhouse, Lever ATS et Remotive Remote Feed.
  - Détection automatique des profils candidats correspondants et envoi instantané des alertes par messagerie WhatsApp ou Telegram.
  - Cadence configurable (`AUTO_SCRAPE_INTERVAL_HOURS=6`, `AUTO_SCRAPE_ENABLED=1`) avec suivi en temps réel du prochain cycle.
  - Nouveaux outils FastMCP : `trigger_autonomous_discovery_cycle`, `get_autonomous_scheduler_status`.
  - Nouvelles routes REST API : `GET /api/scheduler/status`, `POST /api/scheduler/run`, `POST /api/scheduler/config`.
  - Bandeau interactif de monitoring et déclenchement manuel dans `JobSourcesPanel`.
- **Connecteurs ATS & Scraping d'Offres Multi-Plateformes (Chantier Sourcing)** :
  - **Connecteur Greenhouse ATS** : aperçu et import transactionnel depuis les portails d'entreprises.
  - **Connecteur Lever ATS** : extraction des offres tech pour les entreprises africaines utilisant Lever (Wave, Paystack, Chipper Cash) via l'API publique `https://api.lever.co/v0/postings/{site}?mode=json`.
  - **Connecteur Remotive Remote Feed** : ingestion d'opportunités d'ingénierie ouvertes au télétravail mondial (« Worldwide » / « Anywhere ») et ciblant les pays de l'Union Africaine via `https://remotive.com/api/remote-jobs`.
  - Nouveaux outils FastMCP : `import_lever_jobs`, `import_remote_jobs`.
  - Nouvelles routes REST API : `POST /api/sources/lever/import`, `POST /api/sources/remote/import`.
  - Interface utilisateur unifiée `JobSourcesPanel` avec onglets Greenhouse / Lever / Remotive.
- **Simulation Vocale Interactive d'Entretien (Audio Mock Studio)** :
  - Synthèse vocale de la question via Web Speech API (`SpeechSynthesis`) avec voix FR/EN.
  - Reconnaissance vocale temps réel (`SpeechRecognition`) avec chronomètre, pulsation audio et transcription dynamique dans la zone de réponse éditable.
  - Évaluation structurée selon la méthode **STAR** (Situation, Tâche, Action, Résultat), score global (0-100), scores de pertinence technique et de clarté.
  - Identification des points forts et axes d'amélioration concrets, proposition d'une réponse modèle STAR adaptée au poste.
  - Persistance SQLite (`interview_simulations`) et onglet d'historique des simulations dans le frontend.
  - Nouvel outil MCP : `evaluate_interview_answer`.
- **Plan d'Apprentissage Personnalisé (Chantier 10)** :
  - Analyse des lacunes de compétences (skill gaps) détectées lors du matching.
  - Feuille de route en 4 semaines jalonnée d'exercices et d'idées de projets pratiques contextualisés pour l'Afrique.
  - Catalogue de ressources de formation 100% gratuites (documentation officielle, tutoriels, bootcamps).
  - Validation en 1 clic (« Marquer comme acquise ») qui met à jour le profil du candidat dans SQLite et recalcule automatiquement le score de matching.
  - Nouveaux outils MCP : `generate_learning_plan`, `mark_skill_acquired`.
- **Export CSV des Candidatures (Chantier 8)** :
  - Téléchargement en 1 clic de l'ensemble du pipeline de candidatures au format CSV conforme RFC 4180 (`GET /api/applications/export`).
- **Panneau Alertes Emploi & Bot Messagerie dans l'Interface (Chantiers 6 & 12)** :
  - Modale interactive dédiée aux alertes accessibles depuis la barre de navigation.
  - Configuration des critères (pays, score minimum, télétravail exclusif, fréquence quotidienne/hebdomadaire).
  - Liaison directe des comptes WhatsApp et Telegram avec test d'envoi immédiat.
- **200 tests Python pytest passent à 100% au vert** (incluant interviews, learning plan, export CSV et web).
- **Compilation TypeScript & build Vite de production 100% validés** sans avertissement.
- Panneau Greenhouse FR/EN dans Offres Tech : aperçu sans enregistrement,
  import explicite, actualisation du catalogue et provenance sur les cartes.
- Création et sélection de profils dans le tableau de bord, mémorisation du
  profil actif et filtrage des candidatures par candidat.
- Studio d'entretien connecté à une offre et au candidat actif, avec checklist
  persistante dans le navigateur pour chaque couple candidat/offre.
- Relances persistantes des candidatures : prochaine action, date, compteurs et
  vue « À faire aujourd'hui » (relances du jour et en retard), disponibles en FR/EN.
  Nouveau tool MCP `set_application_follow_up` et migration des bases existantes.
- Correction des champs de réponse du matching et validation des requêtes de
  création de profil et de préparation d'entretien.
- Import de CV PDF contenant du texte : extraction, aperçu modifiable et
  validation avant sauvegarde du profil. Limites et OCR : [documentation PDF](docs/resume-pdf.md).
- Pack candidature FR/EN : aperçu modifiable, copie/téléchargement individuel et
  export ZIP des quatre documents. Ajout explicite au suivi avec planification
  d'une relance, sans envoi à l'employeur. [Guide](docs/application-pack.md).
- 187 tests Python passent ; compilation TypeScript et build Vite validés.
- Recherche d'offres configurable : plusieurs portails Greenhouse peuvent être
  actualisés par API/MCP, avec un journal indépendant de chaque collecte.
- Alertes emploi personnalisées : préférences pays/région/mots-clés/télétravail,
  seuil de matching, fréquence quotidienne ou hebdomadaire, historique et actions
  sauvegarder, ignorer ou ne plus proposer.

Voir [le parcours candidat](docs/candidate-journey.md) pour le fonctionnement,
les limites et la vérification manuelle.

---

## 🌍 1. Vision et Mission

**MCP JobPilot Africa** est une plateforme open-source d'accélération de carrière tech et un serveur **Model Context Protocol (MCP)** conçu pour connecter les jeunes diplômés, stagiaires et développeurs juniors africains aux opportunités tech réelles sur le continent et en télétravail international (Remote).

Le projet combine l'intelligence artificielle agentique (FastMCP), une base de données locale sécurisée (SQLite), une API REST performante (Starlette) et une interface web moderne et réactive (React 19 + TypeScript + Tailwind CSS).

---

## 🏗️ 2. Architecture Technique Réalisée

```text
┌────────────────────────────────────────────────────────────────────────┐
│                   CLIENTS & AGENTS IA EXTERNES                         │
│   (Claude Desktop, Cursor IDE, Antigravity, Glama.ai, Web Browsers)    │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
              ┌────────────────────┴────────────────────┐
              │                                         │
     [Protocole MCP Stdio/SSE]                 [API REST HTTP /api/*]
              │                                         │
              ▼                                         ▼
┌──────────────────────────────┐        ┌──────────────────────────────┐
│       SERVEUR FASTMCP        │        │      API WEB STARLETTE       │
│  (12 Outils d'IA Agentique)  │        │  (Endpoints JSON & Dashboard)│
└─────────────┬────────────────┘        └──────────────┬───────────────┘
              │                                        │
              └────────────────────┬───────────────────┘
                                   │
                                   ▼
┌───────────────────────────────────────────────────────────────────────┐
│                     SERVICES MÉTIER & BASE SQLITE                     │
│  • Matching pondéré       • Coaching d'entretien STAR                 │
│  • Génération de pitch    • Suivi dynamique des candidatures          │
│  • Base SQLite locale avec fixtures de démo (Wave, InstaDeep, ...)    │
└──────────────────────────────────┬────────────────────────────────────┘
                                   │
                                   ▼
┌───────────────────────────────────────────────────────────────────────┐
│                 INTERFACE WEB FRONTEND MODERNE                        │
│             (Vite + React 19 + TypeScript + Tailwind CSS v3)          │
│  • Offres Tech            • Matching visuel circulaire                │
│  • Pipeline candidatures  • Studio d'entretien & Checklist interactive│
│  • Profil candidat DAMA   • Copilot IA conversationnel flottant       │
└───────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ 3. Catalogue des Outils MCP Développés (13 / 13)

Tous les outils sont enregistrés sur l'instance unique FastMCP (`src/jobpilot/mcp_app.py`) et validés par les schémas Pydantic v2 :

| # | Outil MCP | Paramètres Clés | Description Fonctionnelle |
| :-: | :--- | :--- | :--- |
| 1 | `search_jobs` | `keywords`, `country`, `remote_only`, `min_duration_months` | Recherche filtrée d'offres tech sur tout le continent. |
| 2 | `get_job` | `job_id` | Détail complet d'un poste, responsabilités et compétences. |
| 3 | `create_job` | `id`, `title`, `company`, `skills`, ... | Enregistrement ou mise à jour d'une opportunité en base. |
| 4 | `get_candidate` | `candidate_id` | Récupération du profil, formation, bio et compétences. |
| 5 | `register_candidate` | `candidate_id`, `full_name`, `country`, `skills` | Création ou mise à jour du profil candidat. |
| 6 | `match_candidate_to_job` | `candidate_id`, `job_id` | Algorithme de score pondéré (0-100%), compétences validées et lacunes. |
| 7 | `parse_resume` | `resume_text`, `candidate_id`, `auto_save` | Analyseur IA de CV : extraction de 100+ compétences, diplômes, langues et mise à jour profil. |
| 8 | `create_application` | `candidate_id`, `job_id`, `status`, `notes` | Création d'une candidature suivie en base SQLite. |
| 9 | `update_application_status`| `application_id`, `status`, `notes` | Cycle de vie : `saved`, `applied`, `interview`, `offer`, `rejected`. |
| 10 | `list_applications` | `candidate_id` | Tableau de bord de suivi des candidatures d'un profil. |
| 11 | `generate_cover_letter` | `candidate_id`, `job_id`, `tone` | Rédaction automatique d'objet d'e-mail, lettre et pitch LinkedIn. |
| 12 | `generate_interview_questions` | `role_title`, `category`, `difficulty` | Simulateur de questions techniques & culturelles (format STAR). |
| 13 | `get_application_checklist` | `candidate_id`, `job_id` | Checklist en 3 phases (Avant / Pendant / Après l'entretien). |

---

## 💻 4. Interface Web Frontend (Vite + React 19 + TypeScript + Tailwind)

Développée dans le dossier `frontend/` avec un design sombre soigné, typographies Google Fonts (*Outfit* et *Inter*), micro-animations et palette harmonieuse (émeraude `#10b981`, cyan `#06b6d4`, violet `#8b5cf6`) :

1. **💼 Onglet "Offres Tech"** (`JobsTab.tsx`) :
   - Moteur de recherche instantané multi-critères (titre, entreprise, stack).
   - Filtre géographique panafricain (Sénégal, Côte d'Ivoire, Rwanda, Nigéria, Kenya, Cameroun).
   - Filtre télétravail / 100% Remote.
   - Bouton d'action et modale de publication d'offres (`NewJobModal.tsx`).
   - Actions rapides par carte : Score Match IA, Lettre/Pitch, Postuler.
2. **🎯 Onglet "Matching IA"** (`MatchingTab.tsx`) :
   - Jauge circulaire animée avec code couleur dynamique (vert >= 75%, orange >= 50%, rouge < 50%).
   - Badges de compétences validées (émeraude) et compétences manquantes (ambre).
   - Recommandation stratégique rédigée par l'IA.
3. **📋 Onglet "Candidatures"** (`ApplicationsTab.tsx`) :
   - Métriques en temps réel (Total, Envoyées, Entretiens, Offres reçues 🎉).
   - Sélecteur de statut interactif synchronisé instantanément avec le backend (`PATCH /api/applications/{id}`).
4. **🎙️ Onglet "Studio d'Entretien"** (`InterviewTab.tsx`) :
   - Simulateur de questions d'entretien avec conseils de réponse basés sur la méthodologie STAR.
   - Checklist interactive avec cases à cocher persistantes et justification de chaque tâche.
5. **👤 Onglet "Mon Profil"** (`ProfileTab.tsx`) :
   - Carte d'identité professionnelle de Dama Soumana (`DAMA-001`).
   - Nuage de compétences techniques et statut de disponibilité immédiate.
6. **🤖 Copilot IA Conversationnel** (`CopilotChat.tsx`) :
   - Tiroir de messagerie flottant en bas à droite avec prompts prédéfinis et conseils carrière en temps réel.
7. **✨ Modale de Lettre & Pitch** (`CoverLetterModal.tsx`) :
   - Boutons de copie en 1 clic pour l'objet de mail, l'accroche LinkedIn et la lettre complète.

---

## 🔧 5. Défis Résolus & Correctifs Majeurs

- **Routage Starlette (Erreurs 404 & 405)** :
  - *Problème* : L'ordre de déclaration dans Starlette interceptait `/api/applications/cover-letter` par la route paramétrée `/{application_id}`.
  - *Solution* : Réorganisation stricte des routes dans `src/jobpilot/web.py` plaçant les routes statiques avant les routes dynamiques.
- **Harmonisation des Schémas Frontend-Backend** :
  - *Problème* : La base SQLite renvoyait `skills`, `remote_allowed` et `country`, provoquant une exception `TypeError: undefined (reading 'map')` dans React.
  - *Solution* : Normalisation défensive dans `App.tsx` et tolérance multi-noms dans `JobsTab.tsx` et `types.ts`.
- **Packaging & Tests Automatisés** :
  - Mise en place d'un fixture de base de données temporaire isolée (`tests/conftest.py`).
  - **34 tests pytest passent à 100% au vert** (incluant les tests bilingues FR/EN et le parser de CV).
  - Build Vite de production sans aucune erreur TypeScript (`tsc -b && vite build` validé).

---

## 🌐 6. Écosystème Open Source & Référencement Mondial

Le projet est désormais armé pour accueillir une communauté mondiale de contributeurs :

1. **📄 Licence & Guides** :
   - [`LICENSE`](LICENSE) : MIT permissive.
   - [`CONTRIBUTING.md`](CONTRIBUTING.md) : Guide d'installation, conventions de commit et workflow de PR.
   - [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) : Charte Contributor Covenant v2.1.
   - [`ROADMAP.md`](ROADMAP.md) : Feuille de route des versions v0.1, v0.2 et v0.3.
2. **🤖 Intégration Continue (CI)** :
   - Workflow GitHub Actions (`.github/workflows/ci.yml`) testant automatiquement chaque commit et PR sous Python 3.10, 3.11 et 3.12.
3. **📋 Modèles d'Issues GitHub** :
   - Proposer une offre tech africaine (`add_job.yml`).
   - Demande de fonctionnalité (`feature_request.yml`).
4. **📦 Indexation Glama.ai** :
   - Enregistré sur l'annuaire mondial Glama sous `Damasoumana1/mcp-jobpilot-africa-` ([glama.ai/mcp/servers/Damasoumana1/mcp-jobpilot-africa-](https://glama.ai/mcp/servers/Damasoumana1/mcp-jobpilot-africa-)).
   - [`Dockerfile`](Dockerfile) dédié ajouté à la racine pour les builds et inspections automatiques.
5. **⭐ Pull Request sur `punkpeye/awesome-mcp-servers`** :
   - PR [#17605](https://github.com/punkpeye/awesome-mcp-servers/pull/17605) soumise pour intégrer le plus grand répertoire communautaire MCP au monde.

---

## 🎯 7. Prochaines Étapes Immédiates (Milestone v0.2.0)

1. **Enrichissement Panafricain des Offres (Complété ✅)** :
   - Base étendue à **27 opportunités tech** réparties sur **14 hubs et pays majeurs** : Burkina Faso, Sénégal, Côte d'Ivoire, Nigéria (Paystack, Flutterwave, Moniepoint), Kenya (Safaricom M-Pesa, Twiga), Rwanda (Irembo, Zipline), Ghana (Zeepay, mPharma), Cameroun (Maviance, Koree), Bénin (FedaPay), Togo (Gozem), Maroc (Chari), Tunisie (InstaDeep), Égypte (Fawry, Swvl), Afrique du Sud (Yoco, Takealot) et Remote International (Turing Africa).
   - Filtre géographique frontend (`JobsTab.tsx`) rendu 100% dynamique.
2. **Analyseur de CV IA (Complété ✅)** :
   - Ajout du 13ᵉ outil FastMCP `parse_resume` et de la route `POST /api/candidates/parse-resume`.
   - Modale intelligente `ResumeParserModal.tsx` permettant de scanner un CV (texte ou fichier), d'extraire automatiquement 100+ compétences tech, l'expérience, les diplômes et de synchroniser le profil candidat en 1 clic.
3. **Support Multilingue i18n (Complété ✅)** :
   - Sélecteur de langue interactif **FR / EN** dans la Navbar avec persistance dans le `localStorage`.
   - Dictionnaire complet de traductions pour tous les onglets, filtres, cartes d'offres, formulaires et Copilot.
   - Génération bilingue (Français et Anglais) des lettres de motivation, objets de mails et pitchs LinkedIn.
4. **Guide Clients MCP & Export de Pack Candidature** :
   - Fichiers de configuration prêts à copier pour Claude Desktop, Cursor IDE et VS Code.


---

*Document généré automatiquement pour le suivi du projet MCP JobPilot Africa.*
