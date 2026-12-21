# PayScope on Render

The hosted app uses FastAPI with the frozen v1 models, and a private Render Postgres database. Both services use the Free plan in Frankfurt. The GitHub Pages version remains independent. Its visitor totals do not carry over.

## Deployment

Use the repository's render.yaml in a Render Blueprint on main. Confirm both resources show Free before applying. Render supplies DATABASE_URL through fromDatabase. Never put a connection string in the repository. The Blueprint disables automatic deployment of later changes.

The app imports the 1,740 historical vacancies once and creates a separate table for live trial events. Only an explicit, valid prediction creates a row. Each anonymous browser uses a random 30-day cookie. Commands use server-side parameters and raw vacancy text from the form is excluded from the predictions table.

## Verification

- Open /healthz to check that the database is reachable and the models loaded.
- Open /stats to review browser counts, prediction counts and feedback. Export /stats.csv before the free database expires in 30 days. This is an aggregate report, not a backup of the full database.
- One browser can submit multiple predictions. Verify the ten external participants separately.
- For isolated tests on Linux, use Python 3.12 and install requirements.txt, psycopg[binary]==3.3.10 and pgserver==0.1.4. Run python render_smoke.py in an isolated development environment. It creates a temporary local test database, exercises startup twice and checks the CSV export. It never uses the production database.

## Web interface

FastAPI serves the bilingual page in `web.html` from / and /stats. The page embeds the skyline and DM Sans fonts (see OFL.txt). On each estimation, the app sends the title and skills to POST /predict. Only successful requests display a new result. The server writes a summary to PostgreSQL and returns a prediction ID for optional feedback. The Activity page reads /api/stats. Browser history only holds the last 15 summaries locally.

For a local service set DATABASE_URL to a disposable PostgreSQL database, install requirements.txt, then run `uvicorn render_app:api --host 127.0.0.1 --port 8000`. On Render reuse the existing database and check /healthz after deployment. The reviewed frontend requires no changes to the database schema or the v1 models.
