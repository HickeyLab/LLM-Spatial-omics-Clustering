"""Build historical B004 tables from saved scores for each label set."""
from pathlib import Path
import csv,itertools,argparse
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
METHODS=dict(Leiden='leiden',FlowSOM='flowsom',SpatialSort='spatialsort',PIXIE='pixie_tiff')
MODELS={'GPT-6.3 Astra':'openai','Claude Opus 5.5':'anthropic','DeepSeek V4.1 Flash 1017':'deepseek','Gemini 4 Argon':'google','Nearest centroid':'nearest_centroid','Logistic regression':'logistic_regression'}
MEANS='all_means'
BOTH='all_means_fractions'
def tables(folder,out,n):
    # Only the 25-label crosswalk excludes Noise alone.
    score='retained' if n==25 else 'fixed'
    f1='retained_macro_f1' if n==25 else 'macro_f1'
    base=ROOT/'docs/tables/current_manuscript'
    d=folder/str(n)
    a=pd.read_csv(d/'annotations.csv').set_index(['method','model','arm'])
    c=pd.read_csv(d/'controls.csv').set_index(['method','model','arm'])
    k=pd.read_csv(d/'granularity.csv').set_index(['method','k'])
    out.mkdir(parents=True,exist_ok=True)
    for q in (3,5,6,7):
        file=f'Table_S{q}.csv'
        source = base if q == 7 else ROOT/'docs/hubmap25/b004/historical_display'
        header,*rows=list(csv.reader((source/file).open()))
        result=[header]
        for r in rows:
            method=METHODS[r[0].split('–')[0]]
            if q==3:
                model=MODELS[r[1]]
                u,v=[a.loc[(method,model,arm),score] for arm in (MEANS,BOTH)]
                t=[f'{u:.2f}',f'{v:.2f}',f'{v-u:+.2f}']
            elif q==5:
                model='openai' if 'Astra' in r[0] else 'anthropic'
                arm='method_named' if r[1]=='Method name' else 'neighborhood'
                u,v=[a.loc[(method,model,x),score] for x in (BOTH,arm)]
                t=[f'{u:.2f}',f'{v:.2f}',f'{v-u:+.2f}',str(c.loc[(method,model,arm),'changed'])]
            elif q==6:
                row=a.loc[(method,MODELS[r[1]],BOTH if 'fractions' in r[2] else MEANS)]
                t=[f"{row[score]:.2f}",f"{row[f1]:.4f}"]
            else:
                t=[f'{v:.4f}' for v in k.loc[(method,int(r[1])),['purity','ARI','NMI']]]
            if n==25:assert r[-len(t):]==t,(q,r,t)
            if n!=25 and q==3 and model=='openai':
                bank=ROOT/'data/frozen/reviewer47_results_20261111/set_inventory.csv'
                with bank.open(newline='') as stream:
                    r[1]=next(v['model'] for v in csv.DictReader(stream) if v['family']==model)
            result.append(r[:-len(t)]+t)
        with (out/file).open('w',newline='') as h:csv.writer(h,lineterminator='\n').writerows(result)
    # Keep the four methods paired within each tissue region. No cell-level independence assumption.
    y=pd.read_csv(d/'annotation_fields.csv')
    x=y[y.model=='anthropic'].pivot(index='field',columns=['arm','method'],values=score)
    delta=x.method_named-x[BOTH]
    assert delta.shape==(2,4) and not delta.isna().any().any()
    pooled=delta.mean(axis=1).to_numpy()
    signs=np.array(list(itertools.product([-1,1],repeat=2)))
    p=np.mean(abs(signs@pooled)>=abs(pooled.sum())-1e-10)
    delta['mean_difference_pp']=pooled
    delta.to_csv(out/'opus_method_name_regions.csv')
    print(n,'Opus method name minus blinded, pp',pooled.mean(),'two-sided exact paired regional p',p)
    obs=pd.read_csv(d/'regions.csv')
    tests=pd.read_csv(d/'tests.csv')
    boot=np.random.default_rng(42).integers(0,8,size=(10000,8))
    for i,r in tests.iterrows():
        z=obs.pivot(index='region',columns='method',values=r.metric)
        diff=100*(z[r['first']]-z[r['second']]).to_numpy()
        assert np.isclose(r.difference_pp,diff.mean())
        tests.loc[i,['low_pp','high_pp']]=np.quantile(diff[boot].mean(axis=1),[.025,.975])
    tests.to_csv(out/'Figure_2_paired_tests.csv',index=False)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('scores',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    for n in (23,25):tables(args.scores,args.out/str(n),n)
