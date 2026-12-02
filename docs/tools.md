# MCP Tools Reference

JobPilot Africa exposes 34 tools via the Model Context Protocol to empower AI agents and candidate workflows:

---

## 1. Job Discovery & Recruiter Management

`get_geography` lists all 55 African Union members and five regions.

`import_greenhouse_jobs` previews or explicitly imports postings from a public Greenhouse board.

`import_lever_jobs` previews or explicitly imports postings from a public Lever ATS portal (e.g. Wave, Paystack).

`import_remote_jobs` previews or imports worldwide and African remote software positions from the Remotive open API.

`refresh_configured_job_sources` triggers automated sync of all configured Greenhouse and Lever sources.

`trigger_autonomous_discovery_cycle` executes an immediate end-to-end autonomous cycle (scraping + matching + alert dispatching).

`get_autonomous_scheduler_status` inspects background scheduler status, intervals, and last execution summary.

`check_expired_jobs` detects and marks expired jobs based on closing dates or HTTP 404/410 checks.

`find_duplicate_jobs` identifies potential duplicate postings across imported job sources.

`list_resume_variants`, `save_resume_variant`, and `tailor_resume_for_job` manage multiple CV variants and generate job-targeted diffs without overwriting the base profile.

`search_talent_pool` discovers candidates who explicitly opted in to recruiter visibility.

`analyze_job_offer` compares pasted offer text against a candidate and optionally saves the report.

`list_job_analyses` retrieves recent saved offer analyses.

### `search_jobs`
Search tech opportunities across Africa by keyword, country, remote allowance, and contract duration.
* **Arguments:**
  * `keywords` (`list[str] | str | None`): Keywords to match against title or description.
  * `country` (`str | None`): Filter by country name (e.g. `"Burkina Faso"`, `"Senegal"`).
  * `remote_only` (`bool`, default: `False`): Filter only positions allowing remote work.
  * `min_duration_months` (`int | None`): Minimum contract duration in months.
* **Returns:** `list[Job]`

### `get_job`
Get complete details of a specific job, including its list of required skills.
* **Arguments:**
  * `job_id` (`str`): Unique job identifier (e.g. `"JOB-001"`).
* **Returns:** `Job`

### `create_job`
Register or update a job opportunity in the database (for recruiters or AI web scraping agents).
* **Arguments:**
  * `job_id` (`str`): Unique identifier for the job.
  * `title` (`str`): Job title.
  * `company` (`str`): Hiring company.
  * `country` (`str | None`): Country.
  * `remote_allowed` (`bool`): Remote eligibility.
  * `employment_type` (`str`): E.g. `internship`, `full-time`.
  * `duration_months` (`int | None`): Contract duration in months.
  * `compensation` (`str | None`): E.g. `Paid`, `Stipend`, `Competitive`.
  * `description` (`str | None`): Role description.
  * `application_url` (`str | None`): Direct application URL.
  * `closing_date` (`str | None`): Deadline.
  * `skills` (`list[str] | str | None`): Required skills.
* **Returns:** `Job`

---

## 2. Candidate Profiles & Skill Matching

### `get_candidate`
Retrieve full candidate profile including skills, availability, and background.
* **Arguments:**
  * `candidate_id` (`str`): Unique candidate identifier (e.g. `"DAMA-001"`).
* **Returns:** `Candidate`

### `register_candidate`
Create or update a candidate profile, with automatic skill registration.
* **Arguments:**
  * `candidate_id` (`str`): Identifier for the candidate.
  * `full_name` (`str`): Full name.
  * `country` (`str`): Country of residence.
  * `skills` (`list[str] | str | None`): List of skills.
* **Returns:** `Candidate`

### `match_candidate_to_job`
Weighted matching calculation taking into account mandatory vs optional skills, mobility/relocation, and targeted recommendations.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `job_id` (`str`): Job identifier.
* **Returns:** `MatchResult` (`match_score`, `semantic_score`, `matching_skills`, `missing_skills`, `recommendations`, `relocation_needed`, `remote_compatible`, `mandatory_skills_met`)

### `parse_resume`
Intelligent resume parser that extracts technical skills, contact coordinates, education degrees, spoken languages, and estimated years of experience, with optional auto-sync to the candidate's profile.
* **Arguments:**
  * `resume_text` (`str`): Raw resume text content.
  * `candidate_id` (`str | None`, default: `None`): Candidate ID to associate or update.
  * `auto_save` (`bool`, default: `False`): When `True`, automatically updates or creates the candidate profile in the SQLite database.
* **Returns:** `dict` containing extracted `skills`, `skills_count`, `full_name`, `email`, `country`, `experience_years`, `education`, `languages`, `summary`, and `auto_saved` status.

---

## 3. Application Lifecycle & Outreach

### `create_application`
Create a new tracked job application for a candidate.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `job_id` (`str`): Job identifier.
  * `status` (`str`, default: `"saved"`): Initial status (`saved`, `applied`, `interview`, `offer`, `rejected`).
* **Returns:** `Application`

### `update_application_status`
Update an application's progress and append interview or feedback notes.
* **Arguments:**
  * `application_id` (`str`): Application identifier.
  * `status` (`str`): Updated status.
  * `notes` (`str | None`): Interview feedback or personal follow-up notes.
* **Returns:** `Application`

### `list_applications`
List all tracked applications, optionally filtered for a specific candidate.
* **Arguments:**
  * `candidate_id` (`str | None`): Optional filter by candidate ID.
* **Returns:** `list[Application]`

### `set_application_follow_up`
Set or clear a dashboard follow-up without changing application status or notes.
* **Arguments:**
  * `application_id` (`str`): Application identifier.
  * `next_action` (`str | None`): Next task, maximum 500 characters.
  * `follow_up_date` (`str | None`): Valid calendar date in `YYYY-MM-DD` format.
* **Returns:** `Application`, including `next_action` and `follow_up_date`.
* Pass `null` for both fields to complete/clear a follow-up. This does not send messages.

### `generate_cover_letter`
Generate a tailored motivation cover letter, catchy email subject line, and concise LinkedIn outreach pitch.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `job_id` (`str`): Job identifier.
  * `tone` (`str`, default: `"professional"`): Tone of outreach.
* **Returns:** `CoverLetter` (`email_subject`, `cover_letter`, `linkedin_pitch`)

---

## 4. Interview Preparation & Coaching

The `prepare_application_pack(candidate_id, job_id, language="fr")` tool returns
four editable document previews (FR/EN): cover letter, email/pitch, checklist and
job/skill summary. It does not send, save or create an application.
See [application packs](application-pack.md) for ZIP export via the web API.

### `generate_interview_questions`
Generate tailored technical and behavioral interview questions based on the candidate's background and the employer's job description.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `job_id` (`str`): Job identifier.
  * `question_type` (`str`, default: `"mixed"`): Question style (`technical`, `behavioral`, `mixed`).
  * `number` (`int`, default: `8`): Number of questions to generate.
* **Returns:** `list[str]`

### `get_application_checklist`
Return a personalized, prioritized action checklist before submitting or attending an interview.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `job_id` (`str`): Job identifier.
* **Returns:** `list[ChecklistItem]`

### `evaluate_interview_answer`
Evaluate a candidate's answer to an interview question using the STAR methodology (Situation, Task, Action, Result) and role criteria.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `job_id` (`str`): Job identifier.
  * `question` (`str`): Interview question asked.
  * `answer` (`str`): Candidate's response.
  * `language` (`str`, default: `"fr"`): Evaluation language (`"fr"` or `"en"`).
* **Returns:** `AnswerEvaluation` (`score`, `star_score`, `relevance_score`, `clarity_score`, `star_breakdown`, `feedback`, `strengths`, `improvements`, `model_answer`)

---

## 5. Learning & Skill Gaps Bridging

### `generate_learning_plan`
Generate a personalized, 4-week milestone-driven learning plan with curated free resources to bridge skill gaps.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `job_id` (`str | None`, default: `None`): Target job identifier (or general career gap analysis).
  * `language` (`str`, default: `"fr"`): Language (`"fr"` or `"en"`).
* **Returns:** `LearningPlan` (`target_role`, `missing_skills`, `skills_detail`, `milestones`, `summary`)

### `mark_skill_acquired`
Mark a technical or soft skill as verified/acquired on a candidate's profile to dynamically improve matching scores.
* **Arguments:**
  * `candidate_id` (`str`): Candidate identifier.
  * `skill_name` (`str`): Skill to add or upgrade.
  * `level` (`str`, default: `"Intermediate"`): Proficiency level.
* **Returns:** `dict` with status and updated candidate skills list.
