"""Isolated integration tests. Install pgserver and psycopg[binary] first."""
import os,tempfile
from pathlib import Path
import pgserver, socket, subprocess
from fastapi.testclient import TestClient
def main():
    with tempfile.TemporaryDirectory() as temp:
        pg=Path(pgserver.__file__).parent/'pginstall'/'bin'
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        subprocess.run([pg/'initdb','-D',temp,'-U','qa','--auth=trust','--no-locale','--encoding=UTF8'],check=True,stdout=subprocess.DEVNULL)
        subprocess.run([pg/'pg_ctl','-D',temp,'-l',str(Path(temp)/'pg.log'),'-o',
                        f"-h 127.0.0.1 -p {port} -c unix_socket_directories=''","-w","start"],check=True)
        try:
            os.environ["DATABASE_URL"]=f"postgresql://qa@127.0.0.1:{port}/postgres"
            from render_app import api,connection
            with TestClient(api,base_url="https://example.test") as a:
                assert a.get("/healthz").json()["database"]=="PostgreSQL"
                html = a.get("/").text
                assert "Azizullo" in html and 'id="numbers" hidden' in html
                example = html.split("function example(name){")[1].split("for(let k in examples)")[0]
                assert "pending()" in example and "show(" not in example and "post(" not in example
                assert "oninput=pending" in html
                assert "stats.csv" in a.get("/stats").text
                assert a.get("/api/stats").json()["total"]["predictions"]==0
                assert a.post("/predict",json={"text":"Chef"}).status_code==422
                r=a.post("/predict",json={"text":"Python developer\nDjango SQL Docker"}).json()
                assert (r["level"],r["pay"])==("Middle",19)
                assert a.post("/predict",json={"text":"Data Analyst\nExcel SQL Power BI"}).json()["pay"]==12.25
                first=a.cookies.get("ps_trial")
                a.cookies.clear()
                item={"id":r["id"],"level":"Middle","pay":17}
                assert a.post("/label",json=item).status_code==409
                assert a.post("/predict",json={"text":"DevOps Engineer"}).status_code==200
                a.cookies.clear()
                a.cookies.set("ps_trial",first)
                assert a.post("/label",json=item).status_code==200
                assert a.post("/label",json=item).status_code==409
            with TestClient(api) as b:
                assert b.get("/api/stats").json()["total"]=={"browsers":2,"predictions":3,"feedback":1}
                assert "TOTAL,2,3,1" in b.get("/stats.csv").text
                assert first not in b.get("/stats.csv").text
                with connection() as db:
                    assert db.execute("SELECT count(*) AS n FROM ps_jobs").fetchone()["n"]==1740
            print("Passed PostgreSQL integration, persistence, predictions, feedback and aggregate CSV.")
        finally:
            subprocess.run([pg/'pg_ctl','-D',temp,'-m','fast','-w','stop'],check=True)
if __name__=="__main__":
    main()
