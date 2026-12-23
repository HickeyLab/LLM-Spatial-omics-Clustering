"""Recompute B004 cell and cluster metrics using the frozen predictions and original splits."""
import json, itertools, argparse
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, adjusted_mutual_info_score
ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'data/frozen'
B=F/'annotation47_results_20261111'
R=F/'reviewer47_results_20261111'
P=json.loads((F/'donor47_results_20261114/scientific_inputs/protocol.json').read_bytes())
V=P['ontology']
METHODS=['leiden','flowsom','spatialsort','pixie_tiff']
FAMILIES=['openai','anthropic','google','deepseek']
MF='all_means_fractions'
def counts(c,y,n):
 return np.bincount(c*n+y,minlength=(c.max()+1)*n).reshape(-1,n)
def confusion(y,p,n):
 return np.bincount(y*(n+1)+np.where(p==-1,n,p),minlength=n*(n+1)).reshape(n,n+1)
def metrics(a):
 d=a.diagonal();rows=a.sum(1);cols=a[:,:len(d)].sum(0);f1=2*d/np.maximum(rows+cols,1)
 return dict(agreement=100*d.sum()/rows.sum(),macro_f1=f1.mean(),weighted_f1=(f1@rows)/rows.sum())
def save(o,name,r):
 pd.DataFrame(r).to_csv(o/(name+'.csv'),index=False)
def load_preds(n=25):
 from collections import defaultdict
 pred=defaultdict(dict)
 for bank in ['reviewer47_deepseek_completion_20261115','astra_prompt_controls_results_20261115']:
  for rec in json.loads((F/bank/'prediction_freeze.json').read_bytes())['records']:
   assert rec['status']=='accepted'
   dest=pred[rec['method'],rec['family'],rec['arm']]
   for c,l in zip(rec['cluster_ids'],rec['labels'],strict=True):
    assert c not in dest and l in range(28)
    dest[c]=l
 for r in pd.read_csv(B/'cluster_predictions.csv',dtype={'cluster_id':str}).itertuples():
  assert V[r.pred_label_code]==r.pred_label
  assert pred[r.method,r.model_family,r.arm][r.cluster_id]==r.pred_label_code
 for r in pd.read_csv(R/'baselines/classifier_cluster_predictions.csv',dtype={'cluster_id':str}).itertuples():
  pred[r.method,r.classifier,r.arm][r.cluster_id]=r.pred_label_code
 for r in pd.read_csv(F/'b004_astra_noise_20261120/cluster_predictions.csv',dtype={'cluster_id':str}).itertuples():
  pred['leiden',r.call_id,r.arm][r.cluster_id]=r.label_code
 if n==25:
  from b004_astra63 import assignments
  # Preserve the contemporaneous baseline for the two matched Table S5 controls.
  pred['leiden','openai','control_baseline']=pred['leiden','openai',MF]
  for (method,arm),values in assignments().items():
   assert set(values)==set(pred[method,'openai',arm])
   pred[method,'openai',arm]=values
 return pred
def run(n,o):
 o.mkdir(exist_ok=True,parents=True)
 names=sorted(P['shared23_ontology']+(['ITLN+ Epithelial','PDPN+ Stromal'] if n==25 else []))
 proj=np.array([names.index(v) if v in names else -1 for v in map(P['projection23'].get,V)])
 assert len(names)==n
 x=pd.read_csv(B/'reference_cells.csv.gz',dtype={m:str for m in METHODS})
 assert (np.array(V)[x.truth_label_code]==x.truth_label).all()
 x['y']=proj[x.truth_label_code];x=x[x.y>=0].copy();t=x[x.split=='test'].copy()
 assert (len(x),len(t))=={23:(203220,62369),25:(209587,63862)}[n]
 coarse=pd.read_csv(R/'granularity/cluster_maps.csv',dtype={'original_cluster_id':str})
 pred=load_preds(n);regs=[];types=[];gran=[];rows=[];labelrows=[];cov=[];regann=[];contr=[];cal=[];clusters=[]
 save(o,'reference_counts',[dict(label=l,all_cells=int(sum(x.y==i)),test_cells=int(sum(t.y==i))) for i,l in enumerate(names)])
 for m in METHODS:
  y=x.y.to_numpy();c,cl=pd.factorize(x[m],sort=True)
  for region,g in x.groupby('File_ID'):
   p=g.y.to_numpy();ci=pd.factorize(g[m],sort=True)[0];a=counts(ci,p,n)
   z=confusion(p,a.argmax(1)[ci],n)
   regs.append(dict(method=m,region=region,cells=len(g),purity=a.max(1).sum()/len(g),ari=adjusted_rand_score(p,ci),ami=adjusted_mutual_info_score(p,ci),**metrics(z)))
  a=counts(c,y,n);assigned=a.argmax(1)[c];z=confusion(y,assigned,n)
  for idx,cid in enumerate(cl):
   freq=a[idx][a[idx]>0]/a[idx].sum()
   clusters.append(dict(method=m,cluster=cid,label=names[a[idx].argmax()],size=a[idx].sum(),purity=freq.max(),shannon=-sum(freq*np.log(freq)),**dict(zip(names,a[idx]))))
  for i,l in enumerate(names):
   types.append(dict(method=m,label=l,support=z[i].sum(),recall=z[i,i]/max(z[i].sum(),1),f1=2*z[i,i]/max(z[i].sum()+z[:,i].sum(),1)))
  for k in [100,200,len(cl)]:
   q=coarse[(coarse.method==m)&(coarse.target_k==k)]
   v=c if k==len(cl) else pd.factorize(x[m].map(dict(zip(q.original_cluster_id,q.coarse_cluster_id))),sort=True)[0]
   assert v.min()==0 and v.max()+1==k
   stats=[]
   for _,g in t.groupby('File_ID'):
    test=x.index.get_indexer(g.index);a=counts(v[test],y[test],n)
    stats.append([a.max(1).sum()/len(g),adjusted_rand_score(y[test],v[test]),normalized_mutual_info_score(y[test],v[test])])
   gran.append(dict(method=m,k=k,**dict(zip(['purity','ARI','NMI'],np.mean(stats,0)))))
  truth=t.y.to_numpy();cluster=pd.Categorical(t[m],categories=cl).codes.astype(int)
  fields={f:np.where(t.File_ID.to_numpy()==f)[0] for f in t.File_ID.unique()}
  assert len(fields)==2 and cluster.min()>=0
  bound={r:100*counts(cluster[ix],truth[ix],n).max(1).sum()/len(ix) for r,ix in fields.items()}
  by={}
  for (method,fam,arm),data in pred.items():
   if method!=m:continue
   assert set(cl).issubset(data),(method,fam,arm)
   codes=proj[[data[cid] for cid in cl]];by[fam,arm]=codes
   p=codes[cluster];keep=p>=0;reg=[]
   desc=dict(method=m,model=fam,arm=arm)
   for f,ix in fields.items():
    keepix=ix[keep[ix]];mat=confusion(truth[ix],p[ix],n);valid=confusion(truth[keepix],p[keepix],n)
    u=metrics(mat);w=metrics(valid)
    result=dict(fixed=u['agreement'],macro_f1=u['macro_f1'],retained=w['agreement'],retained_macro_f1=w['macro_f1'],bound=bound[f])
    reg.append(result);regann.append(dict(**desc,field=f,cells=len(ix),retained_cells=len(keepix),**result))
   rows.append(dict(**desc,cells=len(truth),retained_cells=int(keep.sum()),correct=int((truth==p).sum()),**pd.DataFrame(reg).mean().to_dict()))
   if arm==MF and fam in FAMILIES:
    mat=confusion(truth,p,n)
    if m=='leiden' and fam=='anthropic':
     pd.DataFrame(mat,index=names,columns=names+['Noise']).to_csv(o/'opus_confusion.csv')
    for i,l in enumerate(names):
     labelrows.append(dict(**desc,label=l,cells=mat[i].sum(),kept=mat[i,:n].sum(),correct=mat[i,i],recall=mat[i,i]/max(1,mat[i,:n].sum())))
  for (fam,arm),codes in by.items():
   if arm in ('method_named','neighborhood'):
    baseline='control_baseline' if fam=='openai' and n==25 else MF
    contr.append(dict(method=m,model=fam,arm=arm,changed=int(sum(codes!=by[fam,baseline]))))
  for model in FAMILIES:
   split=pd.read_csv(F/'reviewer47_offline_20261110/calibration_current_bank/calibration_cluster_split.csv',dtype={'cluster_id':str})
   split=split[split.method==m].set_index('cluster_id').partition
   testmask=t[m].map(split).eq('evaluation').to_numpy()
   dev=x[(x.split=='calibration') & x[m].map(split).eq('development')]
   assert set(dev[m]).isdisjoint(t[m][testmask]) and set(dev.File_ID).isdisjoint(t.File_ID)
   cid=pd.Categorical(dev[m],categories=cl).codes.astype(int)
   dref=by[model,MF][cid]
   if n==25:
    # Fit calibration only where the focal model assigned a cell type.
    retained=dref>=0
    dev=dev.loc[retained]
    cid=cid[retained];dref=dref[retained]
   agree=(dref>=0)*np.sum([by[fam,MF][cid]==dref for fam in FAMILIES],axis=0)/4
   weight=dev.groupby('File_ID').File_ID.transform('size').to_numpy()
   from sklearn.linear_model import LogisticRegression
   lr=LogisticRegression(C=1,max_iter=5000).fit(agree[:,None],(dref==dev.y.to_numpy()).astype(int),sample_weight=len(dev)/(2*weight))
   assert lr.coef_[0,0]>0
   constant=np.average(dref==dev.y.to_numpy(),weights=1/weight)
   ref=by[model,MF][cluster];match=(ref>=0)*np.sum([by[fam,MF][cluster]==ref for fam in FAMILIES],axis=0)
   for f,ix in fields.items():
    ix=ix[testmask[ix]]
    # Coverage uses the original eligible population, including exclusions.
    eligible=len(ix)
    if n==25:ix=ix[ref[ix]>=0]
    raw=match[ix]/4;correct=(ref[ix]==truth[ix]).astype(int)
    for variant,est in [('raw',raw),('fitted',lr.predict_proba(raw[:,None])[:,1]),('constant',np.full(len(ix),constant))]:
     ece=sum(abs((correct-est)[est==val].sum()) for val in np.unique(est))/len(est)
     safe=np.clip(est,1e-15,1-1e-15)
     loss=-(correct*np.log(safe)+(1-correct)*np.log(1-safe)).mean()
     cal.append(dict(method=m,model=model,region=f,variant=variant,development=len(dev),test=len(ix),slope=lr.coef_[0,0],intercept=lr.intercept_[0],brier=((correct-est)**2).mean(),log_loss=loss,ece=ece))
    if m!='leiden' or model!='openai':continue
    for cut in range(1,5):
     sel=ix[(ref[ix]>=0)&(match[ix]>=cut)]
     cov.append(dict(field=f,votes=cut,eligible=eligible,kept=len(sel),excluded_pct=100*(1-len(sel)/eligible),agreement=100*np.mean(truth[sel]==ref[sel])))
 for name,data in [('granularity',gran),('regions',regs),('clusters',clusters),('types',types),('annotations',rows),('annotation_fields',regann),('recall',labelrows),('coverage',cov),('controls',contr),('calibration',cal)]:save(o,name,data)
 tests=[];rp=pd.DataFrame(regs);signs=np.array(list(itertools.product([-1,1],repeat=8)))
 for metric in ['weighted_f1','purity']:
  a=rp.pivot(index='region',columns='method',values=metric)
  for m1,m2 in itertools.combinations(METHODS,2):
   delta=(a[m1]-a[m2]).to_numpy()*100
   p=float(np.mean(abs(signs@delta)>=abs(delta.sum())-1e-10))
   tests.append(dict(metric=metric,first=m1,second=m2,difference_pp=delta.mean(),p=p))
 t=pd.DataFrame(tests).sort_values('p');t['holm_p']=(t.p*np.arange(len(t),0,-1)).cummax().clip(upper=1);save(o,'tests',t)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);args=p.parse_args()
 for n in [23,25]:run(n,args.out/str(n))
