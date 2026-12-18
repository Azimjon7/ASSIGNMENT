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
