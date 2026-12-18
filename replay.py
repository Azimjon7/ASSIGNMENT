"""Exercise the update logic with development dates only. Never overwrite v1."""
from train import *
def replay():
    initialize()
    d=dataset()
    d=d[d.day<'2026-03-19']
    stats={}
    for t,name in [('level','Naive Bayes'),('salary','Tree')]:
        rows=d.dropna(subset=[t])
        shared=rows[rows.day>='2026-03-12']
        scores={'evaluation_size':len(shared)}
        for label,last in [('earlier','2026-03-05'),('expanded','2026-03-12')]:
            tr=rows[rows.day<last]
            m=fit(t,name,tr)
            scores[label]={'n':len(tr),'score':metric(t,shared[t],predict(m,shared))}
        stats[t]=scores
    a,b=stats.values()
    stats['both_improve']=a['expanded']['score']>a['earlier']['score'] and b['expanded']['score']<b['earlier']['score']
    stats['scope']='Development replay on 12–18 March, 2026. No live data. No production model change.'
    return stats
if __name__=='__main__': print(json.dumps(replay(),indent=2))
