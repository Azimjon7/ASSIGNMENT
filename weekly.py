"""Run on Mondays with approved API access. No deployment or external writes."""
import os, time, html, argparse, httpx
from datetime import date,timedelta
from train import *
def collect(monday):
    token=os.environ.get('HH_TOKEN')
    agent=os.environ.get('HH_USER_AGENT')
    if not token or not agent: raise SystemExit('Set approved HH_TOKEN and HH_USER_AGENT first. No requests made.')
    start=monday-timedelta(days=7)
    q=dict(area=97,host='hh.uz',text='developer OR разработчик OR analyst OR аналитик OR Python OR SQL OR DevOps OR QA',
           date_from=start.isoformat()+'T00:00:00+0500',date_to=(monday-timedelta(days=1)).isoformat()+'T23:59:59+0500',per_page=100)
    with httpx.Client(headers={'Authorization':'Bearer '+token,'HH-User-Agent':agent},timeout=20) as client:
        for pg in range(20):
            r=client.get('https://api.hh.ru/vacancies',params=dict(q,page=pg))
            r.raise_for_status()
            body=r.json(); rows=[]
            for job in body['items']:
                title=job.get('name','')
                if not role(title): continue
                snippet=html.unescape(re.sub('<[^>]+>',' ',(job.get('snippet') or {}).get('requirement') or ''))
                skills='; '.join(s for s in SKILLS if re.search(r'(?<!\w)'+re.escape(s)+r'(?!\w)',snippet,re.I))
                sal=job.get('salary') or {}
                amounts=[str(sal[k]) for k in ['from','to'] if sal.get(k)]
                pay=' – '.join(amounts)+' '+str(sal.get('currency','')) if amounts else ''
                day=datetime.fromisoformat(job['published_at']).astimezone(timezone(timedelta(hours=5))).date().isoformat()
                rows.append([job['id'],day,title,skills,pay])
            if rows: print('New rows',ingest(pd.DataFrame(rows)))
            if pg+1>=body['pages']:break
            time.sleep(1)

def gate(monday):
    d=dataset()
    start=(monday-timedelta(days=7)).isoformat()
    if start<END: raise ValueError('Use a fresh week after the original test window.')
    previous=joblib.load(ROOT/'models/model_v1.joblib')
    meta=json.loads((ROOT/'models/model_v1.json').read_text())
    compare={}; candidate={}
    if (ROOT/'models/model_v2.json').exists():
        raise SystemExit('Archive the previous candidate before making a new one.')
    for t in previous:
        train=d[(d.day<start)&((d.day<START)|(d.day>=END))].dropna(subset=[t])
        fresh=d[(d.day>=start)&(d.day<monday.isoformat())].dropna(subset=[t])
        if len(fresh)<10 or (t=='level' and fresh.level.nunique()<3):
            raise SystemExit('Gate deferred. Need at least ten labels per task and all three levels in one fresh week.')
        candidate[t]=fit(t,meta[t]['selected'],train)
        compare[t]=dict(n=len(fresh),v1=metric(t,fresh[t],predict(previous[t],fresh)),v2=metric(t,fresh[t],predict(candidate[t],fresh)))
    eligible=compare['level']['v2']>compare['level']['v1'] and compare['salary']['v2']<compare['salary']['v1']
    record=dict(version='v2',created=now(),week=start,comparison=compare,eligible=eligible)
    joblib.dump(candidate,ROOT/'models/model_v2.joblib')
    (ROOT/'models/model_v2.json').write_text(json.dumps(record,indent=2))
    print(record)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--fetch',action='store_true')
    ap.add_argument('--monday',default=now()[:10])
    args=ap.parse_args()
    mon=date.fromisoformat(args.monday)
    mon-=timedelta(days=mon.weekday())
    initialize()
    if args.fetch:collect(mon)
    gate(mon)
