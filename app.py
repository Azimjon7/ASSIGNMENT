"""Local FastAPI service with anonymous logs. All figures in millions of UZS."""
import os,secrets,joblib,uvicorn
from fastapi import FastAPI, HTTPException,Request,Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import Literal
from core import *

api=FastAPI(title="PayScope")
version=os.getenv("PAY_MODEL","v1")
if version not in ('v1','v2'): raise ValueError('Choose v1 or v2')
if version=='v2' and not json.loads((ROOT/'models/model_v2.json').read_text())['eligible']:
    raise ValueError('Candidate failed the gate')
pack=joblib.load(ROOT/f'models/model_{version}.joblib')
def prepare():
    with sqlite3.connect(DB) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS logs (
        id TEXT PRIMARY KEY, visitor TEXT, time TEXT, family TEXT, level TEXT,
        confidence REAL, pay REAL, version TEXT, actual_level TEXT, actual_salary REAL, label_time TEXT)""")
prepare()
class Job(BaseModel):
    text:str=Field(min_length=4,max_length=1600)
class Feedback(BaseModel):
    id:str=Field(min_length=12,max_length=60)
    level:Literal['','Junior','Middle','Senior']=''
    pay:float|None=Field(default=None,ge=.5,le=150,allow_inf_nan=False)

@api.get('/',response_class=HTMLResponse)
def index():
    html=(ROOT/'PayScope.html').read_text(encoding='utf8')
    return html.replace('<script>','<script>window.PYTHON_SERVER=true;').replace('· &nbsp; v1','· &nbsp; '+version).replace('Model results and limitations','Historical v1 results and limitations')

@api.post('/predict')
def estimate(job:Job,request:Request,response:Response):
    lines=job.text.strip().splitlines()
    if not lines or not role(lines[0]) or len(lines[0].strip())<4:
        raise HTTPException(422,'Enter an IT job title on the first line.')
    family=role(lines[0])
    x=[features(lines[0],' '.join(lines[1:]))]
    result=dict(id=secrets.token_hex(16),time=now(),family=family,level=str(pack['level'].predict(x)[0]),
                confidence=float(pack['level'].predict_proba(x).max()),pay=float(pack['salary'].predict(x)[0]),version=version)
    visitor=request.cookies.get('ps','')
    if not re.fullmatch('[a-f0-9]{32}',visitor):
        visitor=secrets.token_hex(16)
        response.set_cookie('ps',visitor,httponly=True,samesite='strict',max_age=2592000,secure=request.url.scheme=='https')
    with sqlite3.connect(DB) as db:
        db.execute("INSERT INTO logs VALUES (:id,:user,:time,:family,:level,:confidence,:pay,:version,NULL,NULL,NULL)",dict(result,user=visitor))
    return result

@api.post('/label')
def feedback(item:Feedback,request:Request):
    if not item.level and item.pay is None: raise HTTPException(422,'Provide a label.')
    with sqlite3.connect(DB) as db:
        n=db.execute('UPDATE logs SET actual_level=?,actual_salary=?,label_time=? WHERE id=? AND visitor=? AND label_time IS NULL',
          (item.level or None,item.pay,now(),item.id,request.cookies.get('ps'))).rowcount
    if not n: raise HTTPException(409,'No matching unlabelled prediction in this browser.')
    return {'saved':True}

@api.get('/monitor')
def monitor():
    with sqlite3.connect(DB) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute("""SELECT substr(time,1,10) as day, version,
        count(DISTINCT visitor) as browsers,count(*) as estimates,count(label_time) as reviews,
        avg(abs(actual_salary-pay)) as reviewed_mae, avg(actual_level=level) as reviewed_accuracy
        FROM logs GROUP BY day,version ORDER BY day DESC""")]
if __name__=='__main__':
    uvicorn.run(api,host=os.environ.get('HOST','127.0.0.1'),port=int(os.environ.get('PORT','8000')),access_log=False)
