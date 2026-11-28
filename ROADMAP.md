# 🗺️ JobPilot Africa Roadmap

This roadmap outlines the planned milestones, upcoming features, and areas where open-source contributors can make the biggest impact.

---

## 🎯 Vision

The platform's scope is the whole African continent, using all 55 AU members and
five regions as its discovery reference. Demo inventory does not define product
coverage. Regional sourcing, eligibility and additional languages are tracked in
[the continental direction](docs/continental-coverage.md).

To build the most accessible, AI-powered career accelerator for African early-career tech talent, powered by the **Model Context Protocol (MCP)**.

---

## 🚀 Milestones

### Milestone 1: Core Foundation & Web UI (v0.1.0 - Completed ✅)
- [x] FastMCP 4.1 server with 12 core tools.
- [x] Starlette REST API endpoints (`/api/jobs`, `/api/candidates`, `/api/match`, `/api/applications`, `/api/copilot/chat`).
- [x] Vite + React 19 + TypeScript + Tailwind CSS modern frontend.
- [x] Weighted matching algorithm (skills, experience, mobility).
- [x] Cover letter & LinkedIn pitch generator.
- [x] CI/CD pipeline on Python 3.10, 3.11, 3.12 with 28 passing pytest tests.

---

### Milestone 2: Data Expansion & Regional Hubs (v0.2.0 - Current Focus 🚧)
- [x] **Job Sourcing Across Africa**:
  - Added 27 high-impact tech opportunities covering Burkina Faso, Senegal, Côte d'Ivoire, Nigeria (Lagos), Kenya (Nairobi), Rwanda (Kigali), Ghana (Accra), Cameroon (Douala/Yaoundé), Benin (Cotonou), Togo (Lomé), Morocco (Casablanca), Tunisia (Tunis), Egypt (Cairo), and South Africa (Cape Town/Johannesburg).
  - Top startups & tech champions featured: Wave, Paystack, Flutterwave, Moniepoint, Safaricom (M-Pesa), InstaDeep, Irembo, Zipline, Zeepay, mPharma, Maviance, FedaPay, Gozem, Chari, Fawry, Swvl, Yoco, Takealot, and Turing Africa.
- [x] **Resume / CV Parser (Completed ✅)**:
  - Added FastMCP tool `parse_resume` and `POST /api/candidates/parse-resume` endpoint.
  - Automatic tech skills extraction (100+ catalog), contact coordinates, education, and language parsing.
  - Interactive modal in React UI with 1-click sample test and instant profile synchronization.
- [x] **Internationalization (i18n) (Completed ✅)**:
  - Multi-language support (English / French) across the React 19 UI with persistent local storage.
  - Interactive language switcher toggle (`FR` / `EN`) in the Navbar.
  - Bilingual cover letters, email subjects, and LinkedIn outreach generation in FastMCP tool and API.


---

### Milestone 3: Advanced AI & MCP Expansion (v0.3.0 - Completed ✅)
- [x] **Vector Search & Semantic Matching**:
  - Local hybrid MVP completed: weighted skills plus cosine-similarity scoring
    for candidate summaries and job descriptions. Embedding-storage/vector-index
    integration remains available for a later external-model implementation.
- [x] **Interactive Mock Audio Interview (Completed ✅)**:
  - Real-time voice interview studio using browser Web Speech API (SpeechSynthesis voice question reading + SpeechRecognition live speech-to-text recording with waveform and timer).
  - Structured STAR method assessment (Situation, Task, Action, Result) with composite scoring, technical relevance and clarity metrics, constructive feedback, and tailored model answers.
  - Persistent SQLite storage (`interview_simulations` table), simulation history view, FastMCP tool `evaluate_interview_answer` and Starlette endpoints.
- [x] **Personalized Learning Plan & Skill Gaps Bridging (Completed ✅)**:
  - Actionable 4-week milestone roadmap based on missing skills detected in matching.
  - Curated 100% free learning resources catalog and African-context practical project ideas.
  - 1-click "Mark as Acquired" capability updating candidate profile in SQLite and refreshing match scores.
  - FastMCP tools `generate_learning_plan`, `mark_skill_acquired` and interactive UI modal.
- [x] **One-Click MCP Client Configurations**:
  - Pre-packaged configuration examples for Claude Desktop, Cursor IDE, VS Code, and remote HTTP clients.
- [x] **WhatsApp / Telegram Bot Connector**:
  - MVP implemented: authenticated candidate linking, Telegram/WhatsApp webhooks,
    career commands, alerts and SQLite action logs.
- [x] **Application Pipeline CSV Export**:
  - RFC 4180 compliant CSV export of candidate tracked applications with dates, follow-up reminders and status history.

---

## 🌟 Good First Issues for Contributors

| Issue | Area | Difficulty |
| :--- | :--- | :--- |
| **Add Tech Jobs for Nairobi & Lagos** | Data / JSON | Easy (Good first issue) |
| **Add English/French Toggle in UI** | React / i18n | Moderate |
| **Resume PDF Text Extractor** | Python / PDF | Moderate |
| **Claude Desktop Setup Guide** | Documentation | Easy |
| **Docker Compose for 1-Click Launch** | DevOps / Docker | Completed ✅ |

---

## 💬 How to Propose New Ideas
Feel free to open a [Feature Request](https://github.com/Damasoumana1/mcp-jobpilot-africa-/issues/new?template=feature_request.yml) or start a [GitHub Discussion](https://github.com/Damasoumana1/mcp-jobpilot-africa-/discussions).
