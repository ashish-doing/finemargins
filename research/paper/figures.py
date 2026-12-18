"""Figures from results.json and the rebuilt samples.  usage: python figures.py"""
import json, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R=json.load(open("results.json")); p=pd.read_csv("penalties.csv")
NAVY,GOLD,GREY="#1f3a5f","#b3261e","#8c8c8c"
plt.rcParams.update({"font.family":"serif","font.serif":["Nimbus Roman","Liberation Serif","DejaVu Serif"],"font.size":10,
    "axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42,"legend.frameon":False})
def save(f,n): f.savefig(n+".pdf",bbox_inches="tight",metadata={"Creator":None,"Producer":None,"CreationDate":None}); f.savefig(n+".svg",bbox_inches="tight",metadata={"Date":None}); plt.close(f)
def bars(ax,x,vals,cis,color,label=None,w=.36):
    ax.bar(x,vals,w,color=color,label=label)
    ax.errorbar(x,vals,yerr=[np.array(vals)-[c[0] for c in cis],np.array([c[1] for c in cis])-vals],fmt="none",ecolor="#333",lw=1,capsize=3)
# 1 conversion by tournament
g=[R["by_tour"][t] for t in ["2018 WC","2022 WC","WWC 2023"]]+[R["gap"]]; x=np.arange(4)
f,ax=plt.subplots(figsize=(6.3,2.6))
for off,k,n,ci,c,lab in [(-.19,"k1","n1","ci1",NAVY,"Shootout"),(.19,"k2","n2","ci2",GOLD,"In-game")]:
    v=[100*d[k]/d[n] for d in g]; bars(ax,x+off,v,[[100*a for a in d[ci]] for d in g],c,lab)
    for xx,vv,d in zip(x+off,v,g): ax.text(xx,4,f"{vv:.1f}%\nn={d[n]}",ha="center",va="bottom",color="white",fontsize=8.5)
ax.set_xticks(x,["2018 World Cup","2022 World Cup","2023 Women's WC","Pooled"]); ax.set_ylim(0,100); ax.set_ylabel("Penalties converted (%)")
ax.legend(ncol=2,loc="lower center",bbox_to_anchor=(.5,1.0)); save(f,"fig_conversion")
# 2 AUC
f,ax=plt.subplots(figsize=(6.3,2.3)); S=R["seeds"]
names=["Model A: pressure only\n(202 penalties)","xG only\n(1,228 late shots)","Model B: xG + pressure\n(1,228 late shots)"]
v=[R["A"]["auc"],R["B"]["auc_xg"],R["B"]["auc"]]
ax.barh(range(3),v,color=[GREY,GOLD,NAVY],height=.62)
for i,vv in enumerate(v): ax.text((R["ceiling"] if i==0 else vv)+.008,i,f"{vv:.3f}",va="center")
ax.axvline(.5,ls="--",c="#444",lw=1); ax.text(.503,-.55,"chance",fontsize=8.5,va="center")
ax.axvline(R["ceiling"],ls=":",c="#222222",lw=1.4); ax.text(R["ceiling"]+.006,.45,f"best a shootout flag\ncan do: {R['ceiling']:.3f}",color="#222222",fontsize=8.5,va="center")
ax.set_yticks(range(3),names); ax.invert_yaxis(); ax.set_xlim(.4,.86); ax.set_xlabel("AUC, 5-fold cross-validation (seed 42)"); save(f,"fig_auc")
# 3 xG quartiles
import importlib
T=R["mh"]["tables"]; E=R["mh"]["edges"]
def wil(k,n,z=1.96):
    q=k/n; d=1+z*z/n; c=(q+z*z/(2*n))/d; h=z*np.sqrt(q*(1-q)/n+z*z/(4*n*n))/d; return [100*(c-h),100*(c+h)]
f,ax=plt.subplots(figsize=(6.3,2.6)); x=np.arange(4)
for off,ia,ib,c,lab in [(-.19,0,1,NAVY,"Knockout stage"),(.19,2,3,GOLD,"Group stage")]:
    v=[100*t[ia]/(t[ia]+t[ib]) for t in T]; ci=[wil(t[ia],t[ia]+t[ib]) for t in T]; bars(ax,x+off,v,ci,c,lab)
    for xx,vv,cc,t in zip(x+off,v,ci,T): ax.text(xx,cc[1]+.6,f"{t[ia]}/{t[ia]+t[ib]}",ha="center",fontsize=8.5)
ax.set_xticks(x,[f"Q{i+1}: xG {E[i]:.3f}–{E[i+1]:.3f}" for i in range(4)],fontsize=8.5); ax.set_ylabel("Shots converted (%)"); ax.legend(); save(f,"fig_xg_bins")
# 4 goal mouth
f,axs=plt.subplots(1,2,figsize=(6.5,1.95),sharey=True)
for ax,sh,t in zip(axs,[1,0],["Shootout (n=123)","In-game (n=79)"]):
    d=p[p.is_shootout==sh]; yw=d.end_y; z=d.end_z.fillna(0)
    ax.axvspan(40-1.33,40+1.33,ymax=(2.67+.15)/4.65,color="#eeeeee")
    ax.plot([36,36,44,44],[0,2.67,2.67,0],c="black",lw=2); ax.axhline(0,c="#999",lw=.8)
    goal=d.is_goal==1; saved=d.outcome.isin(["Saved","Saved to Post"])
    for m,mk,c,lab in [(goal,"o",NAVY,"Goal"),(saved,"s",GOLD,"Saved"),(~goal&~saved,"x","#222222","Off target / post")]:
        ax.scatter(yw[m],z[m],marker=mk,s=14,c=c,label=lab,alpha=.85,linewidths=1.2)
    k=int(((d.end_y-40).abs()<=1.33).sum()); ax.set_title(f"{t}: central {k} ({100*k/len(d):.1f}%)",fontsize=10)
    ax.set_xlim(33,47); ax.set_ylim(-.15,4.8); ax.set_xticks([36,40,44],["left post","centre","right post"])
axs[0].set_ylabel("Height (yd)"); f.tight_layout(); f.legend(*axs[0].get_legend_handles_labels(),loc="upper center",bbox_to_anchor=(.5,.02),ncol=3,fontsize=8.5); save(f,"fig_goalmouth")
# 5 SHAP (appendix)
f,ax=plt.subplots(figsize=(5.5,1.8)); sh=R["shap"]; co=R["A"]["coef"]
lab={"is_shootout":"Shootout","stage_weight":"Stage weight","is_knockout":"Knockout stage","is_sudden_death":"Sudden death"}
k=sorted(sh,key=sh.get,reverse=True); ax.barh([lab[i] for i in k],[sh[i] for i in k],color=NAVY); ax.invert_yaxis()
for n,i in enumerate(k): ax.text(sh[i]+.004,n,f"{sh[i]:.3f}  (β = {co[i]:+.3f})",va="center",fontsize=9)
ax.set_xlim(0,.36); ax.set_xlabel("Mean |SHAP| (log-odds)"); save(f,"fig_shap")
