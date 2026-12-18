"""Shared feature and target rules for PayScope, Python 3.12."""
import json, re, sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
ROOT=Path(__file__).parent.resolve()
DB=ROOT/"data/jobs.db"
RATES=json.loads((ROOT/"data/rates.json").read_text())
def now():
    return datetime.now(timezone(timedelta(hours=5))).isoformat(timespec='seconds')

# These label markers are removed from ALL predictors before fitting.
MARKERS={'Junior':r'\b(?:junior|jr|intern|trainee|стаж[её]р\w*|младш\w*|джун\w*)\b',
 'Middle':r'\b(?:middle|mid|мидл\w*)\b',
 'Senior':r'\b(?:senior|sr|lead|teamlead|старш\w*|ведущ\w*|сеньор\w*|синьор\w*)\b'}
ROLES={'Data science':r'machine learning|data scien|\bml\b|\bai\b|computer vision|искусственн|нейросет|deep learning',
 'Data engineering':r'data eng|инженер данных|dwh|etl\b|big data',
 'Analytics':r'analy[st]|аналит|power bi|\bbi\b|\bsql\b|данных',
 'Testing':r'\bqa\b|тестиров|quality assurance|sdet',
 'Infrastructure':r'devops|\bsre\b|системн\w* админис|сетевой инженер|network engineer|безопасност|cyber|linux|system admin|security',
 'Frontend':r'front.?end|react|vue|angular|версталь',
 'Mobile':r'android|ios\b|flutter|mobile dev|мобильн\w* разраб',
 'Backend':r'back.?end|python|java\b|golang|node\.?js|php|django|\.net',
 'Software':r'develop|программист|разработ|software|full.?stack|1с\b|1c\b|программир',
 'IT services':r'\bit\b|поддержк|информационн\w* систем|product manager|help.?desk|support eng|ux|ui\b|информационн\w* технолог'}
SKILLS=['SQL','Python','Excel','Power BI','Tableau','PostgreSQL','JavaScript','React','Java','Git','Docker','Linux','Django','Pandas','Kubernetes','ClickHouse','Spark','Go','PHP','TypeScript']
def level(title):
    found=[k for k,v in MARKERS.items() if re.search(v,title.lower())]
    return found[0] if len(found)==1 else None

def role(title):
    return next((k for k,v in ROLES.items() if re.search(v,title.lower())),None)

def tokens(s):
    s=re.sub('|'.join(MARKERS.values()),' ',s.lower())
    return re.findall(r'[a-zа-яё0-9]{2,}',s)

def features(title,skills=''):
    return ' '.join(tokens(title+' '+skills)+['role'+(role(title) or 'unknown').replace(' ','').lower()])

def salary(raw):
    raw=str(raw).strip()
    val=re.findall(r'\d+(?:\.\d+)?',re.sub(r'\s','',raw))
    if raw[-3:] not in RATES or not 1<=len(val)<=2: return np.nan
    x=np.mean(list(map(float,val)))*RATES[raw[-3:]]/1e6
    return round(x,5) if 0.5<=x<=150 else np.nan

def ingest(frame):
    with sqlite3.connect(DB) as db:
        db.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,day TEXT,title TEXT,skills TEXT,pay TEXT)')
        db.executemany('INSERT OR IGNORE INTO jobs VALUES(?,?,?,?,?)',frame.fillna('').astype(str).itertuples(index=False,name=None))
        return db.total_changes

def initialize():
    d=pd.read_csv(ROOT/'data/jobs_tashkent.csv',dtype=str)
    return ingest(d[['job_id','job_posted_date','job_title','skills','salary_rate']])

def dataset():
    with sqlite3.connect(DB) as db:
        d=pd.read_sql('SELECT * FROM jobs ORDER BY day,id',db)
    d['role']=d.title.map(role)
    d=d[d.role.notna()].copy()
    d['text']=[features(a,b) for a,b in zip(d.title,d.skills)]
    d['key']=[' '.join(tokens(a.lower())+sorted(set(tokens(b))))+' '+str(level(a)) for a,b in zip(d.title,d.skills)]
    d=d.drop_duplicates('key').copy()
    d['level']=d.title.map(level)
    d['salary']=d.pay.map(salary)
    return d.reset_index(drop=True)
