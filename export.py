from core import *
import joblib,collections
def export():
    m=joblib.load(ROOT/'models/model_v1.joblib')
    l=m['level'][-1]; t=m['salary'][-1].tree_
    d=dataset()
    d=d[d.day<'2026-03-26'].copy()
    d['week']=pd.to_datetime(d.day).dt.to_period('W').astype(str)
    def summary(a):
        counts=collections.Counter(z.strip() for s in a.skills for z in set(s.split(';')) if z.strip() in SKILLS)
        return dict(n=len(a),paid=int(a.salary.count()),skills=counts.most_common(6),levels=[[k,int(g.salary.count()),round(float(g.salary.median()),2)] for k,g in a.dropna(subset=['level','salary']).groupby('level')])
    stats={'All dates':summary(d)}
    for w,a in d.groupby('week'):
        stats[w]=summary(a)
    obj=dict(stats=stats,terms=m['level'][0].get_feature_names_out().tolist(),prior=l.class_log_prior_.tolist(),
        weights=l.feature_log_prob_.tolist(),classes=l.classes_.tolist(),nodes=list(zip(t.children_left.tolist(),t.children_right.tolist(),t.feature.tolist(),t.value.flatten().tolist())),
        words=m['salary'][0].get_feature_names_out().tolist(),roles=ROLES,markers='|'.join(MARKERS.values()),
        median=float(d[d.day<'2026-03-19'].salary.median()),report=json.loads((ROOT/'models/model_v1.json').read_text()))
    html=(ROOT/'template.html').read_text(encoding='utf8').replace('/*DATA*/',json.dumps(obj,ensure_ascii=False).replace('</','<\\/'))
    (ROOT/'PayScope.html').write_text(html,encoding='utf8')
if __name__=='__main__':export()
