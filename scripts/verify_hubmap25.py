"""Replay HuBMAP agreement, bounds, S9, S11 and S12 from aggregate counts, without API calls."""
import csv
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path
from statistics import mean
from math import isclose

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'docs'/'hubmap25'
K=(30,50,75,100,150,200,250,300)
RUNS=('primary','rep2','rep3')
def rows(name):
    with (gzip.open if name.endswith('.gz') else open)(DATA/name,'rt',encoding='utf-8') as h:
        return list(csv.DictReader(h))
def equal(value,expected):
    if not isclose(float(value),float(expected),abs_tol=1e-9,rel_tol=1e-10):
        raise ValueError((value,expected))
def verify():
    if not __debug__:raise RuntimeError('Assertions are required')
    config=json.loads((DATA/'labels.json').read_text())
    labels=config['choices']
    mapping=config['crosswalk']
    assert len(labels)==len(set(labels))==25 and len(mapping)==28
    assert [k for k,v in mapping.items() if not v]==['Noise']
    pop=Counter()
    hist=defaultdict(Counter)
    for x in rows('cluster_reference_counts.csv.gz'):
        n=int(x['count'])
        assert n>0 and mapping[x['reference']] in labels
        pop[mapping[x['reference']]]+=n
        hist[x['donor'],x['field']][x['cluster'],x['reference']]+=n
    assert len(hist)==64 and pop.total()==2103663
    assert pop['ITLN+ Epithelial']==24540 and pop['PDPN+ Stromal']==32818
    rare={k for k,v in pop.items() if v<pop.total()/100}
    assert len(rare)==5
    donors=sorted(set(d for d,f in hist))
    assert len(donors)==8 and all(sum(k[0]==d for k in hist)==8 for d in donors)
    merges={(x['donor'],x['cluster']):x for x in rows('ward.csv')}
    assert len(merges)==2400
    assigned={}
    for x in rows('astra_clusters.csv'):
        k=int(x['k'])
        key=x['donor'],k,x['arm'],x['cluster']
        assert key not in assigned and x['label'] in (config['original'] if key[2]=='native28' else labels)
        assigned[key]=x['label']
    assert len(assigned)==16440
    assert set(assigned)=={(d,k,a,c if k==300 else rec['k'+str(k)]) for (d,c),rec in merges.items() for k in K for a in (RUNS+('native28',) if k==300 else ('sweep',))}
    summary={(int(x['k']),x['arm']):x for x in rows('summary.csv')}
    checks={(x['donor'],x['field'],int(x['k']),x['arm']):x for x in rows('astra_fields.csv')}
    bydonor={(x['donor'],int(x['k']),x['arm']):x for x in rows('astra_donors.csv')}
    assert (len(summary),len(checks),len(bydonor))==(12,768,96)
    tests={(x['donor'],x['field']):x for x in rows('Figure_S9.csv')}
    assert len(tests)==64
    for k in K:
        for arm in (RUNS+('native28','mapped28') if k==300 else ('sweep',)):
            match=Counter()
            f1=[]
            donor_scores=defaultdict(list)
            fields=defaultdict(Counter)
            for (d,f),counts in hist.items():
                supports=Counter()
                predicted=Counter()
                tp=Counter()
                n=counts.total()
                for (c,label),v in counts.items():
                    if k<300:c=merges[d,c]['k'+str(k)]
                    call=assigned[d,k,'native28' if arm=='mapped28' else arm,c]
                    if arm=='mapped28':call=mapping[call]
                    y=label if arm=='native28' else mapping[label]
                    fields[d,c][y]+=v/n
                    supports[y]+=v
                    predicted[call]+=v
                    if call==y:tp[y]+=v
                score=100*tp.total()/n
                match.update(tp)
                donor_scores[d].append(score)
                f1.append(mean(2*tp[l]/max(supports[l]+predicted[l],1) for l in (config['original'] if arm=='native28' else labels)))
                row=checks[d,f,k,arm]
                equal(n,row['cells'])
                equal(tp.total(),row['matches'])
                equal(score,row['agreement'])
                equal(f1[-1],row['macro_f1'])
                if k==300:
                    equal(score,tests[d,f][arm])
                    equal(float(tests[d,f]['mapped28'])-float(tests[d,f]['native28']),tests[d,f]['mapping_pp'])
                    equal(float(tests[d,f]['primary'])-float(tests[d,f]['mapped28']),tests[d,f]['prompt_pp'])
            row=summary[k,arm]
            equal(mean(mean(v) for v in donor_scores.values()),row['agreement'])
            equal(mean(f1),row['macro_f1'])
            for d in donors:
                result=bydonor[d,k,arm]
                equal(mean(donor_scores[d]),result['agreement'])
                if arm!='native28':
                    ceiling=100*sum(max(v.values()) for (dd,c),v in fields.items() if dd==d)/8
                    equal(ceiling,result['ceiling'])
            if arm in ('primary','sweep'):
                equal(mean(match[l]/pop[l] for l in rare),row['rare_recall'])
                equal(100*sum(max(v.values()) for v in fields.values())/64,row['ceiling'])
            print(k,arm,round(float(row['agreement']),4))
    same=Counter()
    for d,c in merges:
        same[d]+=len({assigned[d,300,a,c] for a in RUNS})==1
    assert same=={x['donor']:int(x['identical']) for x in rows('consistency.csv')}
    print('Identical assignments',same.total(),'of',len(merges))
    scores=ROOT/'figures/current_manuscript/Figure_4_benchmark_scores.csv'
    with scores.open() as h:benchmark=list(csv.DictReader(h))
    supervised=rows('supervised_fields.csv')
    assert len(supervised)==384 and len({(r['donor'],r['field'],r['method']) for r in supervised})==384
    for row in benchmark[:8]:
        d=row['key']
        equal(row['astra'],bydonor[d,300,'primary']['agreement'])
        equal(row['ceiling'],bydonor[d,300,'primary']['ceiling'])
        equal(row['eligible_cells'],sum(g.total() for (donor,f),g in hist.items() if donor==d))
        for method in ('xgboost','linear_svm','random_forest','adaboost','seurat','stellar'):
            records=[x for x in supervised if (x['donor'],x['method'])==(d,method)]
            assert len(records)==8
            for r in records:
                equal(r['cells'],hist[d,r['field']].total())
                equal(r['agreement'],100*int(r['matches'])/int(r['cells']))
            equal(row[method],mean(float(x['agreement']) for x in records))
    assert len(benchmark)==31 and sum(int(r['eligible_cells']) for r in benchmark[8:])==961353
    print('All 64 fields, 48 supervised comparisons and 16,440 assignments verified.')
if __name__=='__main__':verify()
