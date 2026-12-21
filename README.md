# PayScope

A machine learning course project for exploring IT seniority and advertised salary in Uzbekistan. It works with archived vacancies, with English and Russian keywords. Salary estimates are exploratory.

[Open PayScope](https://payscope-azimjon-bdi1.onrender.com/) · [See aggregate trial counts](https://payscope-azimjon-bdi1.onrender.com/stats)

Choose an example to fill the job title and skills. Press **Estimate salary and level** to run the models and save a prediction. Editing the form or selecting a different example clears the last result. Select **UZ** for Uzbek. The [Render service](Render.md) uses FastAPI and PostgreSQL.

## Quick start

Download the repository. Open `PayScope.html` in a browser for the offline version. For the Python service use Python 3.12 from the project directory.

```bash
python -m pip install -r requirements.txt
python train.py
python tests.py -v
python app.py
```

Open http://127.0.0.1:8000/ in your browser. Open `PayScope.ipynb` in the same folder to reproduce validation. The notebook reads stored test scores without opening the test again.

## Results

From 1,740 historical HH.uz listings, 572 remained after keyword filtering and likely repost removal. 116 supplied level labels and 149 supplied usable pay. The training and validation period ends March 18, 2026. The one-time test covers March 19–25, 2026.

| Task | Selected course model | Test | Strongest test baseline |
|---|---|---:|---:|
| Job level, macro F1 | Multinomial Naive Bayes | 0.395 | Most common level by role 0.400 |
| Salary, MAE in millions of UZS | Decision tree | 9.76 | Overall median 8.27 |

**Use the median as a reference.** The tree's largest validation miss was 57.5 million UZS for a senior AI architect. Filtering single-use words improved level macro F1 by 0.133. Only six Junior examples were available to train the classifier. Scores shown for individual predictions are uncalibrated.

## Data and privacy

[Javohir Eshonov, Tashkent Job Market Analysis](https://www.kaggle.com/datasets/javohireshonov/tashkent-job-market-analysis) is an archive of HH.uz listings. The CSV and derived data retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Processing includes title filtering, deduplication, masking label words, and converting salary midpoints at the [March 25, 2026 CBU exchange rates](https://cbu.uz/uz/arkhiv-kursov-valyut/json/all/2026-03-25/). There is no automatic live market feed in the browser.

The hosted trial records only anonymous browser identifiers, role families, timestamps, predictions, confidence, version and optional feedback. It does not save raw vacancy text in the application database. Aggregate counts describe active browsers, not verified people. Do not enter personal information. No participant records, keys or runtime database files belong in Git.

## Project structure

- `core.py`, `train.py` and `models/` provide SQLite ingestion, two scikit-learn pipelines, three forward validation rounds, both baselines and saved metrics.
- `app.py` serves the local FastAPI version, with SQLite monitoring at `/monitor`.
- `export.py` generates the offline single-file version. Run after initializing the database.
- `hosted/` contains the public Worker source and D1 schema. Hosted trial results stay separate from offline history.
- `replay.py` illustrates an update on the March 12–18 development week only. `weekly.py` defers a real v2 release until new labelled data are available.
- `docs/` holds experiment logs and both validation error worksheets.

## Operations

Use `docker compose up -d --build` for the local Python server with persistent mounts and an unless-stopped restart policy. Put it behind HTTPS for external access. Run `python service_check.py` to test persistence in a temporary directory with synthetic feedback. Do not treat this test as user activity.

Only after authorized HH access, provide HH_TOKEN and HH_USER_AGENT as environment variables outside this repository. Review the [API terms](https://dev.hh.ru/admin/developer_agreement) first. Run `python weekly.py --fetch` on Monday to collect the preceding week. No scheduler is enabled by default. Require higher macro F1 and lower MAE on the same fresh week before selecting PAY_MODEL=v2 and restarting the Python service. Restore PAY_MODEL=v1 to roll back. The hosted site is pinned to the v1 export until redeployed.

Developed for a university machine learning project by Azimjon and Azizullo Anvarjonov with AI assistance. This repository does not claim participation records or live model-quality results.


## Rebuild the separate D1 version

Use Node.js 24 and Bash from the hosted directory. The project-specific deployment manifest and service credentials are excluded. Create the manifest for your own registered site with a D1 binding named DB.

```bash
cd hosted
mkdir -p .openai
printf '{"project_id":"%s","d1":"DB"}\n' "$YOUR_SITE_PROJECT_ID" > .openai/hosting.json
bash scripts/build.sh
node scripts/validate-artifact.mjs
node scripts/test.mjs
```

The worker in dist/server/index.js includes the inference code and model parameters from worker/page.html. Apply drizzle/0000_events.sql once to a new D1 database through the deployment migration system. Bind it to the worker as DB and publish the built worker. Keep the database across releases. For a rollback, redeploy the previous version with its existing database and verify both the estimate form and /stats. For updates, refresh the exported data in worker/page.html before building. Offline and hosted histories are separate.

For the public Render deployment, use the main link above. The separate D1 and offline versions store their own activity.
