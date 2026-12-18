"""Train on earlier dates. Tune on forward folds. Open the final seven dates once."""
from core import *
import joblib, os
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.dummy import DummyClassifier,DummyRegressor
from sklearn.metrics import f1_score,mean_absolute_error
from sklearn.compose import TransformedTargetRegressor
from sklearn.base import clone

START='2026-03-19'
END='2026-03-26'
DATES=['2026-03-03','2026-03-08','2026-03-13',START]
def models(task):
    if task=='level':
        return {'Majority':DummyClassifier(strategy='most_frequent'),'Role mode':None,
                'Naive Bayes':MultinomialNB(),'Logistic':LogisticRegression(max_iter=1500,class_weight='balanced')}
    return {'Median':DummyRegressor(strategy='median'),'Role median':None,
            'Linear':TransformedTargetRegressor(regressor=LinearRegression(),func=np.log,inverse_func=np.exp),
            '7-NN':KNeighborsRegressor(7),'Tree':DecisionTreeRegressor(max_depth=4,min_samples_leaf=6,criterion='absolute_error',random_state=42)}
def fit(task,name,d,min_df=2):
    est=models(task)[name]
    if est is None:
        agg='median' if task=='salary' else lambda s:s.mode().iloc[0]
        return (d.groupby('role')[task].agg(agg).to_dict(),d.salary.median() if task=='salary' else d.level.mode()[0])
    return Pipeline([('words',CountVectorizer(binary=True,min_df=min_df)),('model',est)]).fit(d.text,d[task])
def predict(m,d):
    return d.role.map(m[0]).fillna(m[1]).values if isinstance(m,tuple) else m.predict(d.text)
def metric(t,y,p):
    return float(mean_absolute_error(y,p) if t=='salary' else f1_score(y,p,average='macro',labels=['Junior','Middle','Senior'],zero_division=0))
def validate(t,name,d,minimum=2,fraction=1):
    folds=[]
    for a,b in zip(DATES,DATES[1:]):
        train=d[d.day<a]
        if fraction<1: train=train.sample(frac=fraction,random_state=42).sort_values('day')
        valid=d[(d.day>=a)&(d.day<b)].copy()
        m=fit(t,name,train,minimum)
        valid['predicted']=predict(m,valid)
        valid['fold_start']=a
        if t=='level' and hasattr(m,'predict_proba'):
            valid['confidence']=m.predict_proba(valid.text).max(axis=1)
        folds.append(valid)
    return pd.concat(folds)
def run(release=False):
    initialize()
    d=dataset()
    dest=ROOT/'models'
    if release and (dest/'model_v1.json').exists():
        raise SystemExit('Frozen release. Use python train.py for CV only.')
    pack={}; info={'created':now(),'test_start':START,'end_exclusive':END}
    for t in ['level','salary']:
        dev=d[d.day<START].dropna(subset=[t])
        cv={}; rows={}
        for name in models(t):
            try:
                v=validate(t,name,dev)
                rows[name]=v
                cv[name]=metric(t,v[t],v.predicted)
            except Exception as e:
                log(t,name,str(e),'failed')
                raise
            log(t,name,cv[name],'forward CV')
        choose=max if t=='level' else min
        best=choose(list(cv)[2:],key=cv.get)
        v=rows[best].copy()
        if t=='salary':
            v['error']=(v.salary-v.predicted).abs()
            v['cause']=np.where(v.groupby('role').id.transform('size')<5,'rare case','missing feature')
            v['note']=np.where(v.cause=='rare case','Few comparable roles in validation','Check seniority, company and pay basis')
            info['margin']=float(v.error.quantile(.8))
        else:
            v['error']=(v.level!=v.predicted).astype(int)
            v['cause']=np.where(v.skills=='','missing feature','other')
            v['note']=np.where(v.skills=='','No skill list','Inspect overlap across levels')
            v=v.sort_values('confidence',ascending=False)
        v.sort_values('error',ascending=False,kind='stable').head(20).drop(columns=['key','text']).to_csv(ROOT/f'docs/errors_{t}.csv',index=False)
        alt=validate(t,best,dev,1)
        fix=metric(t,alt[t],alt.predicted)
        log(t,best,fix,'include one-off tokens')
        curve={}
        for frac in [.5,.75,1]:
            subset=validate(t,best,dev,2,frac)
            curve[str(frac)]=metric(t,subset[t],subset.predicted)
            if frac<1:log(t,best,curve[str(frac)],'training share '+str(frac))
        info[t]=dict(n_train=len(dev),n_cv=len(rows[best]),selected=best,cv=cv,rare_words=fix,learning_curve=curve)
        pack[t]=fit(t,best,dev)
    if release:
        # Selections and range width above are fixed before evaluation.
        for t in pack:
            test=d[(d.day>=START)&(d.day<END)].dropna(subset=[t])
            dev=d[d.day<START].dropna(subset=[t])
            info[t]['n_test']=len(test)
            info[t]['test']={n:metric(t,test[t],predict(fit(t,n,dev),test)) for n in models(t)}
        info['version']='v1'
        joblib.dump(pack,dest/'model_v1.joblib',compress=3)
        (dest/'model_v1.json').write_text(json.dumps(info,indent=2))
    print(json.dumps(info,indent=2))
    return info
def log(task,name,score,reason):
    f=ROOT/'docs/experiments.csv'
    pd.DataFrame([[now(),task,name,reason,score]],columns=['time','target','model','experiment','score']).to_csv(f,mode='a',header=not f.exists(),index=False)
if __name__=='__main__':
    import sys
    run('--release' in sys.argv)
