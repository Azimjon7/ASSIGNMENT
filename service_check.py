"""Run requests against two real local server processes in a temporary copy."""
import subprocess,sys,tempfile,shutil,socket,time
import httpx
from core import *
def run():
    (ROOT/'evidence').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)
        for name in ['app.py','core.py','PayScope.html']:
            shutil.copy(ROOT/name,path)
        (path/'data').mkdir()
        shutil.copy(ROOT/'data/rates.json',path/'data')
        shutil.copytree(ROOT/'models',path/'models')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False) as c:
            for stage in [1,2]:
                proc=subprocess.Popen([sys.executable,'-m','uvicorn','app:api','--host','127.0.0.1','--port',str(port),'--log-level','error','--no-access-log'],cwd=path)
                try:
                    for trial in range(100):
                        try:
                            if c.get('/').status_code==200:break
                        except httpx.ConnectError:time.sleep(.15)
                    else:raise RuntimeError('Server startup failed.')
                    if stage==1:
                        for query in ['Python developer\nDjango SQL Docker','Data Analyst\nExcel SQL Power BI','Frontend developer\nReact TypeScript','DevOps Engineer\nLinux Docker Kubernetes','Разработчик Python\nSQL','QA Engineer\nGit SQL']:
                            r=c.post('/predict',json={'text':query})
                            r.raise_for_status()
                            print(query.splitlines()[0],r.json()['level'],r.json()['pay'])
                        for value in ['',123,'Chef','x'*1601]:
                            assert c.post('/predict',json={'text':value}).status_code==422
                        print('Rejected empty, wrong-type, non-IT and oversized inputs.')
                        # Deliberately fabricated QA feedback to test writes, never a field label.
                        fake={'id':r.json()['id'],'level':'Middle','pay':15}
                        assert c.post('/label',json=fake).status_code==200
                        assert c.post('/label',json=fake).status_code==409
                        print('One synthetic feedback row. Duplicate rejected.')
                    else:
                        results=c.get('/monitor').json()
                        print('After process restart',results)
                        assert results[0]['estimates']==6 and results[0]['reviews']==1
                        with sqlite3.connect(path/'data/jobs.db') as db:
                            d=pd.read_sql('SELECT time, family AS input_summary,level AS prediction_level,pay AS prediction_million_uzs,confidence,version AS model_version,actual_level AS label_level,actual_salary AS label_million_uzs,label_time FROM logs ORDER BY rowid',db)
                        d['source']='LOCAL QA ONLY'
                        d.loc[d.label_time.notna(),'source']='LOCAL QA ONLY - SYNTHETIC FEEDBACK'
                        d.to_csv(ROOT/'evidence/prediction_log_QA.csv',index=False)
                finally:
                    proc.terminate();proc.wait(timeout=15)
if __name__=='__main__':run()
