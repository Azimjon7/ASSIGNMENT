"""PayScope on Render. Run uvicorn render_app:api with DATABASE_URL set."""
import csv
import io
import os
import re
import secrets
from contextlib import asynccontextmanager
from typing import Literal

import joblib
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, ConfigDict
from core import ROOT, role, features, now

models = joblib.load(ROOT / "models/model_v1.joblib")
url = os.environ["DATABASE_URL"]
if not url.startswith(("postgresql://", "postgres://")):
    raise RuntimeError("A PostgreSQL connection is required")

def connection():
    return psycopg.connect(url, connect_timeout=7, row_factory=dict_row)

@asynccontextmanager
async def lifespan(app):
    with connection() as db:
        db.execute("SELECT pg_advisory_xact_lock(77142901)")
        db.execute("""CREATE TABLE IF NOT EXISTS ps_jobs (
            id text PRIMARY KEY, posted date, title text, skills text, advertised_pay text)""")
        db.execute("""CREATE TABLE IF NOT EXISTS ps_predictions (
            id text PRIMARY KEY, visitor text NOT NULL, created_at timestamptz NOT NULL,
            family text NOT NULL, level text NOT NULL, confidence double precision NOT NULL,
            pay double precision NOT NULL, version text NOT NULL, actual_level text,
            actual_pay double precision, reviewed_at timestamptz)""")
        if not db.execute("SELECT 1 FROM ps_jobs LIMIT 1").fetchone():
            with (ROOT / "data/jobs_tashkent.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = [(r["job_id"], r["job_posted_date"] or None, r["job_title"], r["skills"], r["salary_rate"]) for r in csv.DictReader(f)]
            with db.cursor() as cur:
                cur.executemany("INSERT INTO ps_jobs VALUES (%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING", rows)
    yield

api = FastAPI(title="PayScope", lifespan=lifespan, docs_url=None, redoc_url=None)
home = (ROOT / "hosted/worker/page.html").read_text(encoding="utf8")
home = home.replace("Historical classroom demo by Azimjon.", "Presented by Azimjon and Azizullo Anvarjonov.")
home = home.replace("Misolni tanlang va ko‘k tugmani bosing.", "Python yoki boshqa misolni tanlang va ko‘k tugmani bosing.")
home = home.replace("Trial statistics ↗","Statistika ↗")
dashboard = (ROOT / "stats.html").read_text(encoding="utf8")
dashboard = re.sub(r'fetch\("https://[^"]+/api/stats"', 'fetch("/api/stats"', dashboard)
dashboard = dashboard.replace("./stats.html", "/stats").replace("PayScope · Azimjon</p>", "PayScope · Azimjon va Azizullo Anvarjonov</p>")
dashboard = dashboard.replace(">Yangilash</a>", '>Yangilash</a> · <a href="/stats.csv" download>CSV yuklash</a>')
assert 'fetch("/api/stats"' in dashboard and "server=true" in home

class Job(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=4, max_length=1600)

class Label(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-f0-9]{32}$")
    level: Literal["","Junior","Middle","Senior"] = ""
    pay: float | None = Field(default=None, ge=0.5, le=150, allow_inf_nan=False)

@api.get("/", response_class=HTMLResponse)
def index():
    return home

@api.get("/stats", response_class=HTMLResponse)
@api.get("/stats.html", response_class=HTMLResponse)
def stats():
    return dashboard

@api.get("/healthz")
def health():
    with connection() as db:
        db.execute("SELECT 1 FROM ps_predictions LIMIT 1")
    return {"status":"ok","database":"PostgreSQL","model":"v1"}

@api.post("/predict")
def predict(job: Job, request: Request, response: Response):
    parts = job.text.strip().splitlines()
    if not parts or len(parts[0].strip()) < 4 or not role(parts[0]):
        raise HTTPException(422,"Use an IT job title on the first line.")
    visitor=request.cookies.get("ps_trial","")
    if not re.fullmatch("[a-f0-9]{32}",visitor):
        visitor=secrets.token_hex(16)
        response.set_cookie("ps_trial",visitor,max_age=2592000,httponly=True,samesite="lax",
                            secure=bool(os.getenv("RENDER")) or request.url.scheme=="https")
    x=[features(parts[0]," ".join(parts[1:]))]
    row=dict(id=secrets.token_hex(16),time=now(),family=role(parts[0]),
             level=str(models["level"].predict(x)[0]),
             confidence=float(models["level"].predict_proba(x).max()),
             pay=float(models["salary"].predict(x)[0]),version="v1")
    with connection() as db:
        db.execute("""INSERT INTO ps_predictions
          (id,visitor,created_at,family,level,confidence,pay,version)
          VALUES (%(id)s,%(visitor)s,%(time)s,%(family)s,%(level)s,%(confidence)s,%(pay)s,%(version)s)""",
          dict(row,visitor=visitor))
    response.headers["Cache-Control"]="no-store"
    return row

@api.post("/label")
def label(item:Label,request:Request):
    if not item.level and item.pay is None:
        raise HTTPException(422,"Provide a level or advertised pay.")
    with connection() as db:
        n=db.execute("""UPDATE ps_predictions SET actual_level=%s,actual_pay=%s,reviewed_at=now()
          WHERE id=%s AND visitor=%s AND reviewed_at IS NULL""",
          (item.level or None,item.pay,item.id,request.cookies.get("ps_trial"))).rowcount
    if n!=1:
        raise HTTPException(409,"Unknown or previously reviewed estimate.")
    return {"saved":True}

def aggregate():
    counts="""count(DISTINCT visitor) AS browsers, count(*) AS predictions, count(reviewed_at) AS feedback"""
    with connection() as db:
        total=db.execute("SELECT "+counts+" FROM ps_predictions").fetchone()
        days=db.execute("""SELECT to_char(created_at AT TIME ZONE 'Asia/Tashkent','YYYY-MM-DD') AS day, """
            +counts+" FROM ps_predictions GROUP BY 1 ORDER BY 1 DESC").fetchall()
    return total,days

@api.get("/api/stats")
def results(response:Response):
    response.headers["Cache-Control"]="no-store"
    total,days=aggregate()
    return {"total":total,"days":days[:30],"timezone":"Asia/Tashkent"}

@api.get("/stats.csv")
def download():
    total,days=aggregate()
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=["day","browsers","predictions","feedback"])
    writer.writeheader()
    writer.writerows(days)
    writer.writerow(dict(day="TOTAL",**total))
    return Response(buf.getvalue(),media_type="text/csv",
        headers={"Cache-Control":"no-store","Content-Disposition":'attachment; filename="PayScope_stats.csv"'})
