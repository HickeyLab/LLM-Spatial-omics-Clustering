"""Replay B004 compensation using stored Leiden clusters, H5AD centroids and 23/25 labels."""
from rescore_b004 import P, counts, confusion
import argparse, h5py, pandas as pd, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
METHODS={'mesmer':'Mesmer','cellpose_cyto3':'CellposeCyto3','cellposeSAM':'CellposeSAM','cellSAM':'CellSAM','instanseg':'InstanSeg','microSAM':'MicroSAM'}
def obs(path,keys):
 with h5py.File(path) as f:
  def get(k):
   a=f['obs'][k]
   if isinstance(a,h5py.Group):return a['categories'].asstr()[:][a['codes'][:]]
   return a.asstr()[:] if a.dtype.kind=='O' else a[:]
  return pd.DataFrame({k:get(k) for k in keys})
def near(a,b):
 tree=cKDTree(b);dist,idx=tree.query(a,k=2);ids=idx[:,0].copy()
 for j in np.flatnonzero(dist[:,0]==dist[:,1]):
  ids[j]=min(tree.query_ball_point(a[j],r=dist[j,0]+1e-10))
 return dist[:,0],ids
def match(folder,name,period,ref):
 src=obs(folder/f'{name}_{period}REDSEA_leiden.h5ad',['CellID','slide_name','x_centroid','y_centroid','leiden'])
 out=[]
 for region,g in src.groupby('slide_name'):
  r=ref[ref.sample_ID==region].sort_values('ID')
  h=g.sort_values('CellID').copy();a=h[['x_centroid','y_centroid']].to_numpy();b=r[['y','x']].to_numpy()
  assert len(r) and np.isfinite(a).all() and np.isfinite(b).all()
  ds,i=near(a,b);_,j=near(b,a)
  h['distance']=ds;h['mutual']=j[i]==np.arange(len(h));h['ref']=r.ID.to_numpy()[i];h['label']=r.cell_type_update.to_numpy()[i]
  out.append(h)
 frame=pd.concat(out).set_index(['slide_name','CellID']).sort_index()
 assert frame.index.is_unique
 return frame
def evaluate(g,labels):
 n=len(labels);y=pd.Categorical(g.mapped,categories=labels).codes.astype(int);assert min(y)>=0
 ci=pd.factorize(g.leiden)[0];a=counts(ci,y,n)
 p=a.argmax(1)[ci];f=g.index.get_level_values(0)
 def f1(u,v):
  z=confusion(u,v,n);s=z.sum(1)+z.sum(0)[:n];return np.where(s,2*z.diagonal()/np.maximum(1,s),np.nan)
 return np.array([f1(y[f==r],p[f==r]) for r in sorted(f.unique())]),f1(y,p)
def run(folder,out):
 out.mkdir(parents=True,exist_ok=True)
 ref=obs(folder/'20260130_HuBMAP_Yang_annotate_with_area.h5ad',['ID','sample_ID','cell_type_update','x','y'])
 by=[];meta=[];coverage=[]
 for name,method in METHODS.items():
  frames=[match(folder,name,period,ref) for period in ['before','after']]
  for g in frames:g['mapped']=g.label.map(P['projection23'])
  shared=frames[0].index.intersection(frames[1].index)
  for n in (23,25):
   labels=sorted(P['shared23_ontology']+(['ITLN+ Epithelial','PDPN+ Stromal'] if n==25 else []))
   for rule in ('directed_15','directed_10','paired_10'):
    t=15 if rule=='directed_15' else 10
    pair=[g[(g.distance<=t)&g.mapped.isin(labels)] for g in frames]
    if rule=='paired_10':
     common=pair[0].index.intersection(pair[1].index)
     a,b=[u.loc[common] for u in pair]
     good=(a[['x_centroid','y_centroid','ref','label']]==b[['x_centroid','y_centroid','ref','label']]).all(axis=1)
     pair=[a[good],b[good]]
    for region in sorted(ref.sample_ID.unique()):
     if rule=='directed_10':
      for period,g in zip(['before','after'],frames):
       q=g.loc[region]
       for threshold in (5,10,15,'mutual'):
        sel=(q.distance<=10)&q.mutual if threshold=='mutual' else q.distance<=threshold
        coverage.append(dict(method=method,region=region,period=period,threshold=threshold,n=n,total=len(q),matched=sel.sum(),eligible=(sel&q.mapped.isin(labels)).sum()))
    meta.append(dict(method=method,n=n,rule=rule,before=len(pair[0]),after=len(pair[1]),shared=len(shared),matched_before=(frames[0].distance<=t).sum(),matched_after=(frames[1].distance<=t).sum()))
    (a,u),(b,v)=[evaluate(g,labels) for g in pair]
    for i,l in enumerate(labels):
     if rule=='directed_15':
      by.append(dict(method=method,n=n,rule=rule,region='Pooled',label=l,before=u[i],after=v[i],change=v[i]-u[i]))
     else:
      for j,region in enumerate(sorted(ref.sample_ID.unique())):
       start,end=a[j,i],b[j,i]
       if rule=='paired_10' and (np.isfinite(start) or np.isfinite(end)):start,end=np.nan_to_num([start,end])
       if np.isfinite(start+end):by.append(dict(method=method,n=n,rule=rule,region=region,label=l,before=start,after=end,change=end-start))
  print(method,meta[-1],flush=True)
 d=pd.DataFrame(by);d.to_csv(out/'compensation.csv',index=False)
 pd.DataFrame(meta).to_csv(out/'compensation_counts.csv',index=False)
 pd.DataFrame(coverage).to_csv(out/'compensation_matches.csv',index=False)
 rng=np.random.default_rng(20261219);boot=rng.integers(0,8,size=(10000,8));rows=[]
 for n in [23,25]:
  tab=d[d.n==n];print(n,'small',sum(tab[tab.rule=='directed_15'].change.abs()<.05))
  for method,h in tab[tab.rule=='paired_10'].groupby('method'):
   ch=h.groupby('region').change.mean().to_numpy();assert len(ch)==8
   lo,hi=np.percentile(ch[boot].mean(axis=1),[2.5,97.5]);rows.append(dict(n=n,method=method,mean=ch.mean(),lo=lo,hi=hi));print(method,ch.mean())
 pd.DataFrame(rows).to_csv(out/'compensation_intervals.csv',index=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('out',type=Path);args=p.parse_args();run(args.folder,args.out)
