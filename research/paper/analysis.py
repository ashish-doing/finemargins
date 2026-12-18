"""All statistics in the paper.  usage: python build.py <open-data/data> && python analysis.py <open-data/data>"""
import json, numpy as np, pandas as pd, scipy, sklearn
from scipy import stats
from sklearn.linear_model import LogisticRegression as LR
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score as AUC

SEED = 42
STAGE_W = {"Group Stage":0,"Round of 16":.4,"Quarter-finals":.6,"Semi-finals":.8,"3rd Place Final":.7,"Final":1}
FA = ["is_shootout","is_sudden_death","is_knockout","stage_weight"]
FB = ["xg","is_knockout","is_extra_time","stage_weight","minutes_remaining"]
p, l = pd.read_csv("penalties.csv"), pd.read_csv("late_shots.csv")
for d in (p, l): d["stage_weight"] = d.stage.map(STAGE_W)
l["minutes_remaining"] = (90 - l.minute).clip(lower=0)
R = {}

def wilson(k, n, z=1.959964):
    q=k/n; d=1+z*z/n; c=(q+z*z/(2*n))/d; h=z*np.sqrt(q*(1-q)/n+z*z/(4*n*n))/d
    return [c-h, c+h]
def two_rate(k1,n1,k2,n2):
    g=k1/n1-k2/n2; (a,b),(c,d)=wilson(k1,n1),wilson(k2,n2)
    newc=[g-np.sqrt((k1/n1-a)**2+(d-k2/n2)**2), g+np.sqrt((b-k1/n1)**2+(k2/n2-c)**2)]
    t=[[k1,n1-k1],[k2,n2-k2]]
    return dict(k1=k1,n1=n1,k2=k2,n2=n2,gap=g,ci=newc,p_fisher=stats.fisher_exact(t)[1],
                p_chi=stats.chi2_contingency(t,correction=False)[1],ci1=[a,b],ci2=[c,d])
s, i = p[p.is_shootout==1], p[p.is_shootout==0]
R["gap"] = two_rate(int(s.is_goal.sum()),len(s),int(i.is_goal.sum()),len(i))
R["cohen_h"] = abs(2*np.arcsin(np.sqrt(s.is_goal.mean()))-2*np.arcsin(np.sqrt(i.is_goal.mean())))
R["by_tour"] = {t:two_rate(int(g[g.is_shootout==1].is_goal.sum()),int((g.is_shootout==1).sum()),
                           int(g[g.is_shootout==0].is_goal.sum()),int((g.is_shootout==0).sum())) for t,g in p.groupby("tournament")}

def fit(X,y): return LR(C=np.inf, max_iter=20000, tol=1e-10).fit(X,y)
def loglik(X,y):
    q=fit(X,y).predict_proba(X)[:,1]; return float(np.sum(y*np.log(q)+(1-y)*np.log(1-q)))
T = pd.get_dummies(p.tournament, drop_first=True).astype(float).values
sh = p[["is_shootout"]].values.astype(float); y=p.is_goal.values
lr = 2*(loglik(np.hstack([sh,T,sh*T]),y)-loglik(np.hstack([sh,T]),y))
R["interaction"] = dict(chi2=lr, df=2, p=stats.chi2.sf(lr,2))
R["ceiling"] = AUC(y, -p.is_shootout)

cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
oof = lambda d,cols,c=cv: cross_val_predict(LR(), d[cols], d.is_goal, cv=c, method="predict_proba")[:,1]
def hm_se(a,n1,n0):
    q1=a/(2-a); q2=2*a*a/(1+a); return np.sqrt((a*(1-a)+(n1-1)*(q1-a*a)+(n0-1)*(q2-a*a))/(n1*n0))
def delong(y,a,b):
    y=np.asarray(y); P=y==1; V1=[];V0=[];au=[]
    for x in (a,b):
        k=(x[P][:,None]>x[~P][None,:])+.5*(x[P][:,None]==x[~P][None,:]); V1.append(k.mean(1));V0.append(k.mean(0));au.append(k.mean())
    S=np.cov(V1)/P.sum()+np.cov(V0)/(~P).sum(); d=au[0]-au[1]; z=d/np.sqrt(S[0,0]+S[1,1]-2*S[0,1])
    return dict(diff=d,z=z,p=2*stats.norm.sf(abs(z)))
a = AUC(y, oof(p,FA)); n1=int(y.sum()); n0=len(y)-n1
R["A"] = dict(auc=a, goals=n1, misses=n0, z=(a-.5)/hm_se(a,n1,n0), coef=dict(zip(FA,LR().fit(p[FA],y).coef_[0])))
R["A"]["p"] = 2*stats.norm.sf(abs(R["A"]["z"]))
null_se = hm_se(.5,n1,n0)
R["A"]["mde"] = next(x for x in np.arange(.5,.8,.0005) if (x-.5-1.959964*null_se)/hm_se(x,n1,n0) >= .841621)
pa, px = oof(l,FB), oof(l,["xg"])
R["B"] = dict(auc=AUC(l.is_goal,pa), auc_xg=AUC(l.is_goal,px), delong=delong(l.is_goal,pa,px))
lrB = 2*(loglik(l[FB],l.is_goal)-loglik(l[["xg"]],l.is_goal))
R["B"]["lr_chi2"], R["B"]["lr_p"] = lrB, stats.chi2.sf(lrB,4)
seeds=[]
for sd in range(200):
    c=StratifiedKFold(5,shuffle=True,random_state=sd); a1=oof(l,FB,c); b1=oof(l,["xg"],c)
    d=delong(l.is_goal,a1,b1); seeds.append((AUC(p.is_goal,oof(p,FA,c)), AUC(l.is_goal,a1), AUC(l.is_goal,b1), d["diff"], d["p"]))
S=np.array(seeds)
R["seeds"]=dict(A=[*np.percentile(S[:,0],[2.5,50,97.5])], B=np.median(S[:,1]), xg=np.median(S[:,2]),
                diff=[*np.percentile(S[:,3],[2.5,50,97.5])], p_med=np.median(S[:,4]), share_sig=(S[:,4]<.05).mean())

def mh(d, ctx="is_knockout"):
    bins=pd.qcut(d.xg,4); tabs=[]
    for _,g in d.groupby(bins,observed=True):
        k,o=g[g[ctx]==1],g[g[ctx]==0]
        tabs.append([int(k.is_goal.sum()),int(len(k)-k.is_goal.sum()),int(o.is_goal.sum()),int(len(o)-o.is_goal.sum())])
    Rr=Ss=PR=MIX=QS=0; num=den=0
    for a_,b_,c_,d_ in tabs:
        n=a_+b_+c_+d_; r=a_*d_/n; s_=b_*c_/n; P=(a_+d_)/n; Q=1-P
        Rr+=r;Ss+=s_;PR+=P*r;MIX+=P*s_+Q*r;QS+=Q*s_
        num+=a_-(a_+b_)*(a_+c_)/n; den+=(a_+b_)*(c_+d_)*(a_+c_)*(b_+d_)/(n*n*(n-1))
    OR=Rr/Ss; se=np.sqrt(PR/(2*Rr*Rr)+MIX/(2*Rr*Ss)+QS/(2*Ss*Ss))
    chi=num*num/den
    return dict(tables=tabs, OR=OR, ci=[OR*np.exp(-1.96*se),OR*np.exp(1.96*se)], chi2=chi, p=stats.chi2.sf(chi,1),
                edges=[float(l.xg.quantile(q)) for q in (0,.25,.5,.75,1)])
R["mh"]=mh(l)
ko, gr = l[l.is_knockout==1], l[l.is_knockout==0]
for d in (l,):
    dx=120-d.x; d["dist"]=np.hypot(dx,40-d.y)
    d["angle"]=np.abs(np.arctan2(44-d.y,dx)-np.arctan2(36-d.y,dx))
ko, gr = l[l.is_knockout==1], l[l.is_knockout==0]
R["select"]=dict(n=[len(ko),len(gr)], xg=[ko.xg.mean(),gr.xg.mean()], ks=stats.ks_2samp(ko.xg,gr.xg)[:2],
    mw=stats.mannwhitneyu(ko.xg,gr.xg).pvalue, dist=stats.mannwhitneyu(ko.dist,gr.dist).pvalue,
    angle=stats.mannwhitneyu(ko.angle,gr.angle).pvalue, geo_auc=AUC(l.is_goal,oof(l,["dist","angle"])))
R["resid"]=[float((ko.is_goal-ko.xg).mean()), float((gr.is_goal-gr.xg).mean())]
dec=l.groupby(pd.qcut(l.xg,10),observed=True)[["xg","is_goal"]].mean(); R["calib_mad"]=float((dec.xg-dec.is_goal).abs().mean())

# sensitivity to the late-game cut-off
import build_late
R["cutoff"]={str(c):{k:v for k,v in mh(build_late.late(c)).items() if k in ("OR","ci","p")}|{"n":len(build_late.late(c))} for c in (70,75,80)}
# within-penalty (exploratory; definitions fixed before running)
central=(p.end_y-40).abs()<=1.33
miss=p[p.is_goal==0]; off=miss.outcome.isin(["Off T","Post","Wayward"])
def cmpf(flag,d): 
    a_=d.is_shootout==1; return two_rate(int(flag[d.index][a_].sum()),int(a_.sum()),int(flag[d.index][~a_].sum()),int((~a_).sum()))
R["central"]=cmpf(central,p); R["offtarget"]=cmpf(off,miss)
R["outcomes"]=pd.crosstab(p.outcome,p.is_shootout).to_dict()
R["pen_xg"]=[float(p.xg.min()),float(p.xg.max())]
sd=p[p.is_sudden_death==1]; R["sd"]=[int(sd.is_goal.sum()),len(sd)]
men=p[p.tournament!="WWC 2023"]; R["men"]=two_rate(int(men[men.is_shootout==1].is_goal.sum()),int((men.is_shootout==1).sum()),int(men[men.is_shootout==0].is_goal.sum()),int((men.is_shootout==0).sum()))
X=p[FA].values; c_=np.array(list(R["A"]["coef"].values()))
R["shap"]=dict(zip(FA,np.abs(c_)*np.abs(X-X.mean(0)).mean(0)))
# one pooled model over penalties + late shots
both=pd.concat([p.assign(is_penalty=1,is_extra_time=p.period.isin([3,4]).astype(int)), l.assign(is_penalty=0,is_shootout=0)])
cols=["xg","is_penalty","is_shootout","is_knockout"]
m=fit(both[cols],both.is_goal); q=m.predict_proba(both[cols])[:,1]; Xd=np.c_[np.ones(len(both)),both[cols]]
se=np.sqrt(np.diag(np.linalg.inv((Xd*(q*(1-q))[:,None]).T@Xd)))
R["pooled"]={n:[b_,b_-1.96*e,b_+1.96*e] for n,b_,e in zip(["const"]+cols,np.r_[m.intercept_,m.coef_[0]],se)}
R["versions"]=dict(numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__)
json.dump(R, open("results.json","w"), indent=1, default=float)
print(json.dumps({k:v for k,v in R.items() if k!="outcomes"}, default=lambda v: round(float(v),4)))
print(pd.crosstab(p.outcome,p.is_shootout))
