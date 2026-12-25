"""Independently check physical settlements and revealed follow-through against prelocked interventions.
No cross-key action selection. Do not drop unresolved opportunities silently."""
from nbase import *
from ncp import csvtext
import chancecheck as cc
from statistics import fmean
import re
YARD=T/'deeper'
def describe(v,raw):
    plate=raw['world']['night'];states={a['step']:a for a in plate}
    i=len(v['force']);turn=v['pub']['board']['round']
    assert states[i]==v['pub']
    def snapshot(q):
        b=q['board']
        return dict(round=b['round'],hand=[h['kind']for h in b['hand']],hp=b['hp'],block=b['block'],energy=b['energy'],
            bag=sum(n for x,n in b['bag']),discard=len(b['discard']),top=len(b['top']),bottom=len(b['bottom']),
            enemies=[[x['hp'],x['intent']]for x in b['enemies']])
    later=sorted(t for t,b in states.items()if t>=i and b['board']['round']>turn)
    result=dict(after1=snapshot(states[i+1])if i+1 in states else None,
      next_hand=snapshot(states[later[0]]) if later else None)
    return result
def check(tag):
    f=YARD/tag;c=cc.CH/tag
    lock=read(f/'locked.json')
    assert lock['frozen']==fh(f/'decisions.gz')and lock['keyproof']==fh(f/'replay/readback.gz')
    study=YARD/(tag+'-roster.json')
    assert fh(study)==lock['book']
    plan=read(study);job=read(c/'spec.gz');done=read(c/'done.gz')
    assert job['domain']=='plans_'+tag and len(job['roots'])==plan['eligible']
    assert job['n']==plan['evaluation'] and job['roots']==read(cc.CH/'frozen'/f'plans_{tag}.gz')
    assert done['inputs']==fh(c/'spec.gz')and job['grade']=='FULL'
    assert job['verifier']==fh(base.TARGET/'build/key2/verify.exe')=='b1885a8a8cc8218d43ce1a158b12cde97118d7d2d4be33ead3dbad341690a802'
    tariff=read(f/'replay/readback.gz')
    numbers={(s['root'],s['i']):i for i,s in enumerate(job['roots'])}
    paid={a for _,_,_,vs in tariff['items']for a in vs}
    keys=set();activity=Counter();records={};tied={};seen={};missing=[];anchors=set()
    for name,h,request,completed,dt in done['files']:
        blob=c/name;assert fh(blob)==h
        y=read(blob)
        label,stage=name.split('/')[1].rsplit('-',1)
        assert int(stage)==y['id']
        i=numbers[label,y['id']];s=job['roots'][i];k=y['j']
        assert 0<=k<job['n'] and(i,k)not in anchors
        anchors.add((i,k))
        assert sig(s)==y['ref']and s['row']['master']==y['master']
        key=int(sig(['COMBAT-PLAN-1','conditional','plans_'+tag,label,y['id'],k])[:15],16)
        assert key==y['key']and key not in keys and key not in paid
        keys.add(key)
        assert len(y['out'])==request and sum(z['value']['verified']for z in y['out'])==completed
        assert sorted(s['paths'])==sorted(a for z in y['out']for a in z['labels'])
        assert len({tuple(z['seq'])for z in y['out']})==request
        for z in y['out']:
            a=z['value']
            for v in z['labels']:assert s['paths'][v]['path']==z['seq']
            if not a['verified']:
                assert a['status']=='ActionLimit'
                missing.append([i,k,z['labels'],a['status']])
                for v in z['labels']:records[i,k,v]=None
                continue
            x=cc.confirm(s,k,z)
            x.update(describe(s,a))
            if x['observed'] is not None:
                stamp=(i,tuple(z['seq']),x['observed'])
                assert tied.setdefault(stamp,x['action'])==x['action']
                seen[i,tuple(z['seq'])]=1
            activity.update(physical=1,logical=len(z['labels']),steps=x['physical'],policy=x['price'],cpu=x['cpu'],
                             b=x['b'],c=x['c'],d=x['d'],decisions=x['choices'])
            for v in z['labels']:records[i,k,v]=x
    assert len(anchors)==job['n']*plan['eligible']and len(records)==3*len(anchors)
    doc=[[[records[i,j,v]for v in ('P','W','draw')]for j in range(job['n'])]for i in range(len(job['roots']))]
    dig=put(c/'observations.gz',doc)
    heads=put(c/'physical.json',dict(observations=dig,channel=job['verifier'],job=fh(c/'done.gz'),
              lock=fh(f/'locked.json'),keys=len(keys),conditions=len(paid),observed=len(tied),seen=len(seen),events=activity,missing=missing,
              check=fh(Path(__file__)),reader=fh(Path(cc.__file__))))
    print(tag,heads,len(keys),len(paid),activity,len(missing))
def path(tag,i,k,labels):
    f=cc.CH/tag
    spec=read(f/'spec.gz')['roots'][i];coord=f"raw/{spec['root']}-{spec['i']}/{k}.gz"
    receipt=next(x for x in read(f/'done.gz')['files']if x[0]==coord)
    src=f/coord;assert fh(src)==receipt[1]
    kv=read(src);out=[]
    for symbol in labels:
        row=next(z for z in kv['out']if symbol in z['labels'])
        a=row['value'];cc.confirm(spec,k,row);w=a['world']
        frames={q['step']:q for q in w['night']}
        seq=w['tape'];step=len(spec['force']);t=step+len(spec['paths'][symbol]['path'])
        for u in range(step,len(seq)):
            state=frames[u];b=state['board'];r=state['legal'][seq[u]]
            wid=re.search('hand_idx: ([0-9]+)',r)
            card=b['hand'][int(wid[1])]['kind']if wid else ''
            out.append(dict(tag=tag,index=i,source=spec['root'],root_no=spec['i'],h=k,key=kv['key'],choice=symbol,
                step=u,acting='forced'if u<t else'P',turn=b['round'],hp=b['hp'],energy=b['energy'],block=b['block'],
                enemy=','.join(str(x['hp'])for x in b['enemies']),hand=' '.join(x['kind']for x in b['hand']),
                bag=sum(num for _,num in b['bag']),top=len(b['top']),discard=len(b['discard']),
                index_played=seq[u],action=r,card=card,end=w['settled'][0]['hp'],win=int(w['settled'][0]['win']),ref=receipt[1]))
    return out
if __name__=='__main__':check(sys.argv[1])
