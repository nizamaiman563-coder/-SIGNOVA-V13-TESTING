SIGNOVA V13 — Lavender Streamlit Research Intelligence
=====================================================
This is a Streamlit rewrite of the supplied V12 application. It preserves the
exact questionnaire JSON, draft answer key and statistical analysis engine.
No simulated responses or embedded credentials. Database access is server-side.

DEPLOY FROM GITHUB
1. Use a PRIVATE GitHub repository (the answer key must not be public).
   You can create SIGNOVA-V13 or use the existing repository. If using the same
   repository, stop the Render service to avoid running two versions in parallel.
   Upload the extracted V13 files/folders at the root, not the ZIP itself.
   Include .streamlit/config.toml and .gitignore. Do not upload secrets.toml.
   Old V12 files are not needed by Streamlit. Replace requirements.txt.
2. Supabase: reuse your existing project and the five tables in signova_private.
   Do not rerun setup.sql if already configured. No migration required for the
   V12 schema. Use the Session pooler URI (port 5432), replace the password
   placeholder with the percent-encoded DB password, require SSL. The application
   explicitly requests sslmode=require. No Data API is needed.
3. In Anaconda Prompt, cd into the extracted V13 folder. Run:
      python generate_admin_hashes.py
   Use new distinct passwords of at least 12 characters. The output is already
   formatted as TOML; copy both lines privately. Do not screenshot or share.
4. Open https://share.streamlit.io/ and connect GitHub. Choose Create app / deploy
   an app from an existing repository. Enter the repo, branch main, and entrypoint
   streamlit_app.py. Choose a unique app URL, e.g. signova-v13 (if available).
   In Advanced settings choose Python 3.12 and paste these Secrets (examples only):

   DATABASE_URL = "postgresql://postgres.PROJECT_REF:ENCODED_PASSWORD@POOLER_HOST:5432/postgres?sslmode=require"
   ADMIN_HAZIQAH_HASH = "salt:hash"
   ADMIN_NIZAM_HASH = "salt:hash"

   Replace every example value. Each generated hash is 48 lowercase hex digits,
   colon, 64 lowercase hex digits. No extra key prefix inside the quoted value.
   Deploy. Set app sharing to public if needed, while leaving GitHub private.
   Only the app is public; the researcher interface requires username/password.
   No PUBLIC_ORIGIN, Gunicorn command, Render or API key required.

LOCAL TESTING (uses the real configured PostgreSQL database; use a test project)
1. Copy secrets_example.toml to .streamlit/secrets.toml and fill in real values.
   NEVER commit this file to GitHub.
2. python -m pip install -r requirements.txt
3. python -m streamlit run streamlit_app.py
4. Open http://localhost:8501 (or the address shown by Streamlit).

RESPONDENT FLOW
One shared landing page -> Respondent -> Start new -> optional recovery code
saved privately -> eligibility -> demographics -> 30 original sign pages ->
30 improved sign pages -> ergonomics and preference -> Pilot feedback -> submit
-> rest checkpoint -> Actual study (63 pages) -> submit -> thank you.
All completed pages are committed to Supabase before advancing. The last stage
requires final submission; a fully answered but unsubmitted stage is a draft.
If the browser closes or reloads, use the optional recovery code on the same
public link to resume. No email, username, or password is required to start.
Recovery codes are anonymous bearer secrets: never share them. Unsubmitted
selections on the current page may be lost. Lost recovery codes cannot be
recovered; anonymous access cannot prevent all duplicate participants.
Timing is server-observed and includes rerun, network and browser delays, not
laboratory reaction time. Restarting/resuming a page restarts that page's timer.

RESEARCHER FLOW
Landing -> Researcher login -> Haziqah or Nizam -> enter private password.
All analytics and report generation require a valid server-side DB session.
Login attempts limited globally; sessions expire after 8 hours, reload requires
login again. No demo data. Pilot/Actual analysed separately. Select a respondent
or all respondents; PDF Studio generates Both (19 pages) or one stage (10 pages).
Data management provides JSON backup, coded CSV, item timings CSV and codebook.
Backups include completed responses, not administrator secrets or draft data.
Supabase remains authoritative. Existing V12 completed records are compatible;
V12 browser cookies do not automatically transfer to Streamlit recovery codes.

BEFORE OFFICIAL DATA COLLECTION
Use a separate test database/project if possible. Test both admin logins,
wrong passwords and logout, anonymous eligibility, Pilot then Actual, resume
via recovery code after tab reload, PDF/CSV, mobile display, and database counts.
Confirm all 30 answer keys, translation and statistical assumptions with the
supervisor. Repeated Pilot/Actual exposure can bias results. No familiarity
measure in the latest questionnaire. Regression is not part of required methods.
Production PostgreSQL and full Streamlit browser integration have NOT been tested
in the build environment; Streamlit/psycopg could not be installed there.
Free hosting may sleep and may be resource-limited. Export private backups often.
