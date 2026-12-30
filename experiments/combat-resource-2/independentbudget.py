
"""Read saved actions and settlement tables independently. No policy imports here."""
from budgetenv import *
from collections import defaultdict
from statistics import mean
import csv
def sheet(name):
    with (DOC/name).open('r',encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def same(x,y):assert abs(x-y)<1e-8,(x,y)
def utility(z):
    h=z['settled'];assert z['won']==(h>0)
    return h+46*int(h>0)
def donor(a):
    d=defaultdict(list)
    for i,x in a:d[i].append(x)
    assert len(d)==32
    return mean([mean(l)for l in d.values()])
def independent():
    freeze=get('freeze.json');f=get('scored.gz')
    groups=get('roles.json')['groups']
    assert len({r['donor']for r in freeze['rows']})==32
    assert all(r==groups['test'][r['id']]for r in freeze['native'])
    assert not {r['prefix']for r in groups['dev'].values()}&{r['prefix']for r in groups['test'].values()}
    cases=f['cases'];keys={g['id']:g for g in cases}
    evidence=sheet('COLUMNS.csv')
    cols={(x['id'],int(x['k']),x['branch']):x for x in evidence}
    roots=sheet('ROOTS.csv')
    reg={(x['id'],x['method']):x for x in roots}
    assert len(roots)==len(reg)==len(cases)*len(freeze['styles'])
    num=0;delta=defaultdict(list);readout=Counter();seen=set()
    for g in cases:
        key=g['id'];hours=defaultdict(list)
        x=g['head'];n=x.get('resource',{})
        for k in range(f['count']):
            d=get(f'scored/{key}-{k}.gz');assert d['ticket']not in seen
            seen.add(d['ticket'])
            for j,rec in d['runs'].items():
                z=rec['result'];row=cols[key,k,j]
                assert utility(z)==int(row['U']) and z['settled']==int(row['hp'])and z['paid']==int(row['paid'])
                same(utility(z)-utility(d['runs']['A']['result']),float(row['du']))
                hours[j].append(utility(z))
                num+=1
        values={'A':hours['A']}
        for m in freeze['styles']:
            row=reg[key,m];j=g['index'].get(m)
            if j is None:
                assert row['category']=='none'and row['t']==''
            else:
                forced=mean(hours[j])-mean(hours['A'])
                same(forced,float(row['t']))
                b=n['methods'][m];assert int(j)==b['j']
                a,c=b['quote']['test']
                if len(a)==len(c)==8:
                    diffs=[r-l+46*((r>0)-(l>0))for l,r in zip(a,c)]
                    sd=(sum((w-mean(diffs))**2 for w in diffs)/56)**.5
                    assert (mean(diffs)>.6+.2*sd)==(m in g['ok'])
            values[m]=hours[j]if m in g['ok']else hours['A']
            same(mean(values[m])-mean(values['A']),float(row['real']))
            readout[m+'_'+row['category']]+=1
        for name in get('roots.json')['paired']:
            l,r=name.split('-');delta[name].append((g['r']['donor'],mean(values[l])-mean(values[r])))
    for name,entries in delta.items():same(donor(entries),get('roots.json')['paired'][name]['du']['avg'])
    scores=get('read/cold/score.gz')['counters']
    assert num==len(cols)==len(evidence)==scores['fights']
    native=get('read/cold/native.gz')['counters']
    rows=sheet('NATIVE.csv');m=len(freeze['arms'])
    assert len(rows)==native['FULL']==34*m
    controls=defaultdict(dict)
    for row in rows:
        k=row['id'];arm=row['method']
        x=get('native/full/main/'+k+'.gz')['runs'][arm]['result']
        rev=get('native/full/inverse/'+k+'.gz')['runs'][arm]
        assert int(row['hp'])==x['settled']and utility(x)==int(row['u'])
        assert sum(x['fees'])==int(row['paid'])and x['drink']==int(row['pot'])
        same((x['whole']+rev['ns'])/2e6,float(row['wall']))
        if int(row['primary']):controls[arm][k]=utility(x)
    for key,summary in get('fights.json')['paired'].items():
        x,y=key.split('-')
        assert controls[x].keys()==controls[y].keys()and len(controls[x])==32
        same(mean([v-controls[y][k]for k,v in controls[x].items()]),summary['du']['avg'])
    z=get('hidden.json');assert z['off']==34
    live=sum(t['arm']!='shadow'for t in z['items'])
    assert live==get('fights.json')['changes']==native['changes']
    assert sum(t['arm']=='shadow'for t in z['items'])==sum(bool(g['index'])for g in cases)
    assert len(seen)==len(cases)*8 and not seen&{k['salt']for k in z['items']}
    assert native['shadow']==32
    scores['missingPOR']=scores.get('missingPOR',0)
    info(save('audit.json',dict(scores=scores,native=native,shadow=z['off'],permutations=len(z['items']),interventions=live,
       cases=len(cases),observations=len(seen),categories=readout,safety=get('safety.json'),freeze=digest(OUT/'freeze.json'))))
if __name__=='__main__':independent()
