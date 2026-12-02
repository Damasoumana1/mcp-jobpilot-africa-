# MCP JobPilot Africa

[![CI](https://github.com/Damasoumana1/mcp-jobpilot-africa-/actions/workflows/ci.yml/badge.svg)](https://github.com/Damasoumana1/mcp-jobpilot-africa-/actions/workflows/ci.yml)
[![GitHub Stars](https://img.shields.io/github/stars/Damasoumana1/mcp-jobpilot-africa-?style=social)](https://github.com/Damasoumana1/mcp-jobpilot-africa-)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python: >=3.10](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![FastMCP](https://img.shields.io/badge/MCP-FastMCP_v2-purple.svg)](https://github.com/jlowin/fastmcp)
[![Damasoumana1/mcp-jobpilot-africa- MCP server](https://glama.ai/mcp/servers/Damasoumana1/mcp-jobpilot-africa-/badges/score.svg)](https://glama.ai/mcp/servers/Damasoumana1/mcp-jobpilot-africa-)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

> 🌟 **If you find this project impactful, please give it a Star on GitHub!** It helps African tech talent gain visibility across the global AI ecosystem.

**MCP JobPilot Africa** is an AI-powered Model Context Protocol (MCP) server designed to match African early-career talent with tech internships and job opportunities. It equips AI agents with tools for discovery, profile matching, gap analysis, application tracking, and interview coaching.

---

## 🎯 Features

**Continental scope:** JobPilot Africa supports discovery across all 55 African Union members and five regions, independently of the countries represented in its demo jobs. Country aliases work across French and English. See [continental coverage and direction](docs/continental-coverage.md).

- **Pasted offer analysis**: Compare an external job posting with a candidate's skills, review quoted evidence, and save reports locally. See [scope and API](docs/offer-analysis.md).

- **Job Discovery**: Search tech opportunities across Africa by keyword, country, remote allowance, and contract duration.
- **Skill Matching & Gap Analysis**: Match candidate profiles against job prerequisites, compute match scores (0–100%), and receive targeted learning recommendations.
- **Application Tracking & Follow-ups**: Track applications through `saved`, `applied`, `interview`, `offer`, and `rejected`; record a next action and date, and see reminders due today or overdue.
- **Application Pack**: Prepare four editable FR/EN documents for a job, copy or download each one, or export the reviewed versions as a ZIP. Add a job to tracking explicitly and schedule a follow-up; no application is sent to an employer. See the [application pack guide](docs/application-pack.md).
- **Resume Import**: Parse pasted resume text or extract text from a PDF, review the result, and choose whether to update a candidate profile. PDF import does not perform OCR. See [PDF support and limits](docs/resume-pdf.md).
- **Automatic Job Refresh**: Configure multiple Greenhouse boards, refresh them
  through the API or MCP, and review isolated success/error runs.
- **Interview Preparation**: Generate contextual technical and behavioral interview questions tailored to the candidate's profile and the employer's stack.
- **Preparation Checklist**: Generate an actionable, prioritized preparation plan for upcoming interviews.
- **WhatsApp / Telegram Connector**: Link an authenticated candidate to a chat or
  phone number, receive career commands and trigger job alerts through secured
  webhooks. See [the messaging guide](docs/messaging.md).
- **Semantic Matching**: Combine weighted skill coverage with local
  candidate-to-job text similarity and expose a separate `semantic_score`.
- **Personalized Job Alerts**: Configure country, region, keywords, remote
  work, minimum match score and daily/weekly frequency; review history and
  save, ignore or dismiss opportunities.

---

## 📂 Project Structure

```text
mcp-jobpilot-africa/
├── data/                  # Demo JSON profiles and local SQLite storage
│   ├── candidates.json
│   └── jobs.json
├── docs/                  # Architecture & Tool documentation
│   ├── architecture.md
│   └── tools.md
├── src/
│   └── jobpilot/
│       ├── database/      # SQLite connection, schema, and demo seed
│       ├── models/        # Pydantic v2 schemas (Job, Candidate, Application, MatchResult, ...)
│       ├── services/      # Matching, messaging, job search, interview prep
│       ├── tools/         # FastMCP tools
│       ├── mcp_app.py     # Shared FastMCP server instance
│       └── server.py      # Entrypoint & CLI runner (stdio, sse, http)
└── tests/                 # Isolated pytest suite with dynamic SQLite fixtures
```

---

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/Damasoumana1/mcp-jobpilot-africa-.git
cd mcp-jobpilot-africa-

# Create and activate virtual environment
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

# Install in editable mode
pip install -e .
```

### 2. Run the Server

#### Standard IO (`stdio` - Recommended for Claude Desktop / Cursor / Cline):
```bash
python -m jobpilot.server
```

#### Server-Sent Events (`sse`):
```bash
python -m jobpilot.server --transport sse --host 127.0.0.1 --port 8000
```

#### Interactive Web Dashboard:
```bash
python -m jobpilot.server --web
# Ou directement :
python -m jobpilot.web
```
Ouvrez ensuite votre navigateur sur **http://localhost:8000** pour explorer les offres, tester le matching en direct, suivre vos candidatures et générer vos questions d'entretien.

#### FastMCP Dev Inspector:
```bash
fastmcp dev inspector src/jobpilot/server.py:mcp
```

---

## 🔌 Connecting to Claude Desktop / Cursor

Add the following to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "jobpilot-africa": {
      "command": "python",
      "args": [
        "-m",
        "jobpilot.server"
      ],
      "cwd": "C:/Users/user/Desktop/mcp-jobpilot-africa"
    }
  }
}
```

Ready-to-copy configurations are available in [configs/](configs/). Complete setup
instructions for Claude Desktop, Cursor, VS Code/Copilot, and remote ChatGPT-compatible
clients are documented in [docs/mcp-clients.md](docs/mcp-clients.md).
The end-to-end LLM test scenario is available in [docs/llm-mcp-test.md](docs/llm-mcp-test.md).
The prioritized implementation backlog is available in [docs/product-roadmap.md](docs/product-roadmap.md).

## Authentication API

The web API provides account registration, login, logout, session inspection,
account updates, password changes and account deletion:

```text
POST /api/auth/register
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
PATCH /api/auth/me
DELETE /api/auth/me
POST /api/auth/password
```

Sessions use an HttpOnly, SameSite=Lax cookie. In local development the cookie is
served over HTTP; production deployments must use HTTPS and set a secure deployment
configuration. Password changes revoke all sessions. Account deletion removes the
account's candidate profiles, applications, analyses and sessions. Web account
credentials are separate from the Bearer token used by remote HTTP MCP clients;
OIDC for MCP is a separate roadmap item.

### Remote HTTP MCP

For a local network test:

```bash
python -m jobpilot.server --transport http --host 127.0.0.1 --port 8000 --bearer-token "replace-me"
```

The MCP endpoint supports `Authorization: Bearer replace-me`. Browser origins can be
added with `--cors-origin` or the `MCP_CORS_ORIGINS` environment variable. Production
deployments must run behind HTTPS.

---

## 🛠️ MCP Tools Overview (24 Tools)

| Tool Name | Parameters | Description |
| :--- | :--- | :--- |
| `get_geography` | none | All 55 AU members, country aliases and five regions. |
| `import_greenhouse_jobs` | `board`, `company`, `save` | Preview or import real postings with source metadata. See [job sources](docs/job-sources.md). |
| `search_jobs` | `keywords`, `country`, `region`, `remote_only`, `min_duration_months` | Search opportunities using country names/codes and five African regions. |
| `get_job` | `job_id` | Retrieve complete job details and required skills. |
| `analyze_job_offer` | `candidate_id`, `job_text`, `title`, `company`, `source_url`, `save` | Explain skill coverage from pasted text and optionally save the report. |
| `list_job_analyses` | `candidate_id` | Retrieve the latest saved offer reports. |
| `create_job` | `job_id`, `title`, `company`, `skills`, ... | Register or update a job opportunity in the database. |
| `get_candidate` | `candidate_id` | Retrieve full candidate profile including skills. |
| `register_candidate` | `candidate_id`, `full_name`, `country`, `skills`, ... | Create or update candidate profile and skills. |
| `match_candidate_to_job` | `candidate_id`, `job_id` | Weighted matching score, gap analysis, and mobility compatibility. |
| `parse_resume` | `resume_text`, `candidate_id`, `auto_save` | Parse resume text for skills and education, with optional profile update. |
| `create_application` | `candidate_id`, `job_id`, `status` | Create a tracked application record. |
| `update_application_status` | `application_id`, `status`, `notes` | Update application progress and notes. |
| `set_application_follow_up` | `application_id`, `next_action`, `follow_up_date` | Set or clear a follow-up reminder; does not send messages. |
| `list_applications` | `candidate_id` | List tracked applications for a candidate. |
| `generate_cover_letter` | `candidate_id`, `job_id`, `tone` | Generate tailored cover letter, email subject, and LinkedIn pitch. |
| `generate_interview_questions` | `candidate_id`, `job_id`, `question_type`, `number` | Generate targeted technical and behavioral questions. |
| `get_application_checklist` | `candidate_id`, `job_id` | Generate a prioritized preparation checklist. |
| `prepare_application_pack` | `candidate_id`, `job_id`, `language` | Preview four editable FR/EN documents; does not save or send an application. |
| `refresh_configured_job_sources` | none | Refresh every Greenhouse board configured with `GREENHOUSE_SOURCES`. |
| `get_job_alert_preferences` | `candidate_id` | Read personalized alert preferences. |
| `update_job_alert_preferences` | `candidate_id`, filters and frequency | Configure personalized alerts. |
| `preview_job_alerts` | `candidate_id` | Preview matching opportunities without recording delivery. |
| `run_personalized_job_alerts` | `candidate_id` | Record newly delivered personalized alerts. |

---

## 🧪 Running Tests

The test suite runs with fully isolated, temporary SQLite databases:

```bash
pytest -v
```

---

## 💻 Modern Web UI (Vite + React 19 + Tailwind CSS)

To launch the modern frontend application:

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser to experience:
- Interactive tech job explorer with continent-wide filters and remote badges
- Real-time AI weighted matching score with visual breakdown & skill gaps
- Application pipeline with status tracking and scheduled follow-up reminders
- Editable FR/EN application pack with per-document copy/download and ZIP export
- Resume text and PDF import with a review step before profile updates
- Interview studio with AI question generation and preparation checklists
- Tailored cover letter & LinkedIn pitch generator with 1-click clipboard copy
- Floating AI Career Copilot assistant

---

## 🤝 Contributing & Community

We are building **MCP JobPilot Africa** as an open-source, community-driven ecosystem to accelerate early-career tech talent across the African continent! Contributions of all forms are celebrated and welcomed:

- 💼 **Add tech jobs**: Use our [Submit Job Form](https://github.com/Damasoumana1/mcp-jobpilot-africa-/issues/new?template=add_job.yml) to add local and remote opportunities.
- 🤖 **Build MCP tools**: Extend `src/jobpilot/tools/` with new agentic capabilities (resume parsing, skill verification, mock audio interviews).
- 🎨 **Enhance the Web UI**: Improve React components, Tailwind styling, charts, or accessibility.
- 🌍 **Internationalization (i18n)**: Help translate JobPilot Africa into French, Arabic, Swahili, Portuguese, and more.
- 🐛 **Report issues**: Found a bug or edge case? Open an issue using our [Bug Report Form](https://github.com/Damasoumana1/mcp-jobpilot-africa-/issues/new?template=bug_report.yml).

### 👥 Contributors Hall of Fame

A massive thank you to everyone shaping the future of African tech talent! 🌟

<p align="center">
  <a href="https://github.com/Damasoumana1/mcp-jobpilot-africa-/graphs/contributors">
    <img src="https://contrib.rocks/image?repo=Damasoumana1/mcp-jobpilot-africa-" alt="Contributors" />
  </a>
</p>

*Check out our [Contributing Guide](CONTRIBUTING.md) and [Code of Conduct](CODE_OF_CONDUCT.md) to make your first commit.*

---

## 📄 License

Distributed under the [MIT License](LICENSE).
