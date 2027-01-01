"""Offline mutation testing. Disallow state and evidence substitutions."""
from runtime12 import *
from contracts12 import failures
from measures12 import stats,code
import copy
def reject(fn):
    try:fn()
    except (KeyError,ValueError,AssertionError,IndexError,RuntimeError)as e:return [type(e).__name__,str(e)[:128]]
    raise AssertionError('fault accepted')
def compare():
    rows=read(W/'evidence/fit.gz')
    exact=read(W/'review/chance.gz')['start']
    keys={x['c']:x['truth'][0]for x in exact}
    tally=Counter();score=defaultdict(list)
    beta=read(W/'evidence/beta.json')['modes'];diffs=[]
    for z in rows['dev']:
        c=z['b'];p=z['plan'];s=z['sim'];before=z['base'];k=code(c)
        if p:
            assert p['state']==k and sum(x[0]for x in p['paths'])==p['den']
            assert p['prob']==sum(x[0]for x in p['paths']if x[1])/p['den']
            if p['strict']:
                assert np.allclose([p['prob'],p['moment']],keys[sig(c)][:2])
                tally['strict']+=1
        if s:
            assert s['state']==k and s['key']<1200000000000000 and s['stream']=='sim12'
            diffs.append([s['hp']-z['yp'][1],s['hp']-z['yp'][0]])
        tally.update(states=1,planning=bool(p),simulation=bool(s),joint=bool(p and s))
        for mode,coefficients in beta.items():
            kind,fusion=mode.split('_')
            x=ev.design(c,*before,p,s,kind,fusion)
            y=before[:2] if x is None else [sum(float(w[i])*v for w,v in zip(coefficients,x))+(before[i]if fusion=='residual'else 0)for i in range(2)]
            assert np.allclose(y,z[mode],rtol=0,atol=2.e-6)
            score[mode].append(np.array(y)-z['yp'])
    print(tally,flush=True)
    bad=failures();r=next(x for x in rows['dev']if x['plan']and x['sim'])
    b=r['b'];p=r['plan'];s=r['sim']
    def readout(p,s):
        return ev.design(b,*r['base'],p,s,'both','residual')
    for f,val in [('state','sibling'),('target',88),('version',11),('unit','wrong')]:
        bad['actual_plan_'+f]=reject(lambda:readout(dict(p,**{f:val}),s))
    for f,val in [('state','sibling'),('depth',3),('stream','Y'),('origin','D3'),('policy','Plan'),('unit','wrong')]:
        bad['actual_sim_'+f]=reject(lambda:readout(p,dict(s,**{f:val})))
    assert readout(p,s)is not None and readout(None,None)is None
    assert ev.calc(42,None,None,'residual')==42
    records=[]
    from fixed12 import pool
    m=ev.load()
    for item in pool('dev'):
        job,msg=item['old'][0];words=item['t']['words']
        class Reader:
            def score(self,q):
                self.bs=[r['end']for r in q['c_menu']]
                return None,self.values
        acts=job['indices'];columns=msg['columns']
        bs=[row[i]['bound'] for i in range(len(acts))for row in columns if row[i].get('bound')is not None and row[i]['hp'] is None]
        if not bs:continue
        eng=Revised(m)
        alt=eng.prices(bs,msg['deck'],1);base=net.Quotes(m).prices(bs,msg['deck'],1)
        assert alt==eng.prices(bs,msg['deck'],1)
        reader=Reader();reader.values=base
        oldv=adaptive7.aggregate(job,msg,words,reader)['values']
        assert reader.bs==bs
        pos=0
        for a in range(len(acts)):
            for j,col in enumerate(columns):
                if col[a].get('error')or col[a]['hp']!=None:continue
                i=pos;pos+=1
                if oldv[a]is None or abs(alt[i]-base[i])<.0002:continue
                reader.values=base[:];reader.values[i]=alt[i]
                updated=adaptive7.aggregate(job,msg,words,reader)['values']
                pred=oldv[:];pred[a]+=(alt[i]-base[i])/len(columns)
                assert all(u==v or abs(u-v)<1.e-6 for u,v in zip(updated,pred))
                records.append([item['t']['root'],a,j,code(bs[i]),base[i],alt[i],1/len(columns),oldv,updated])
    print('single branch checks',len(records));assert len(records)>=8
    online=Counter()
    for f in (W/'pricepilot/E12').glob('*.gz'):
        t=read(f)['result']
        for e in t['updates']:
            x=e['features']
            if x is not None:
                y=np.array(e['before'])+np.dot(x,beta['both_residual'])
                assert abs(y-e['after']).max()<.00001
                online.update(planning=int(x[5]),sim=int(x[6]),joint=int(x[5]*x[6]))
            else:assert e['after']==e['before']
    assert online['joint']>0
    print(online)
    save(W/'review/evidence.gz',dict(census=tally,signed_bias=np.mean(diffs,axis=0),scores={k:np.abs(v).mean(0)for k,v in score.items()},
        faults=bad,branches=records,online=online))
if __name__=='__main__':compare()
