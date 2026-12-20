"""Second-pass source genealogy, state and physical key inventory from the committed receipts."""
from bv import *
from collections import Counter,defaultdict
from itertools import combinations
import public8 as pub
import draw,corpus,keys8,labels8
def domain_id(s):
    return sig([pub.fingerprint(s),pub.resource(s),s['act'],s['region'],s['monster_visits'],s['boss']])
def useful(s):
    return [s['act'],s['floor'],s['region'],pub.fingerprint(s),pub.resource(s)]
def inspect(phase,offset,branches):
    fp=U/'catalog'/phase/f'{offset:05d}.gz'
    if fp.exists():return
    v=load(draw.path_of(phase,offset));parents={};starts=[];actives=[];unsupported=[];members=[];losses=[]
    full=[];truth=Counter()
    for ix in v['blocks']:
        blk=load(U/'blocks'/phase/f'{ix:05d}.gz')
        for rec,a in zip(blk['receipts'],draw.raw(phase,ix),strict=True):
            w=a['world'];s=a['seed']
            assert rec['signature']==a['signature'] and s not in parents and a['arm']=='L'
            parents[s]=a
            eligible=list(pub.candidates(a))
            req={q['step']:q for q in a['query']}
            for r in eligible:
                t=r['step'];p=dict(r['ov_pre'],boss=req[t]['boss'])
                assert req[t]['hash']==sig(pub.query(w,r,req[t]))
                key=sig([domain_id(p),[pub.fingerprint(z) for z in pub.post(r)]])
                members.append([s,t,key])
            starts.append([s,rec['path'],rec['hash'],rec['verification'],len(w['settled']),len(eligible)])
    if branches:
        branch_file=U/'branch-verified'/phase/f'{offset:05d}.gz'
        for r in load(branch_file):
            root=r['root'];s=root['seed'];j=root['step']
            assert s in parents
            for i,e in enumerate(r['ends']):
                f=U/e['file'];a=load(f);w=a['world']
                assert a['signature']==e['signature'] and sig(w['tape'][:j])==root['prefix']
                assert w['tape'][j]==i and all(q['base']==q['choice'] for q in a['model_requests'] if q['kind']=='card' and q['step']!=j)
                full.append([s,j,i,int(root['action']==i),e['file'],digest(f),e['status']])
    for t,a,h in corpus.plan_inputs(phase,offset):
        s=t['seed'];k=t['kind'];entry=parents[s]
        p,states,requests,law=draw.bind(t,entry)
        assert sig(a['law'])==sig(law)
        assert t['keys']==[keys8.keys(phase,j) for j in range(t['ix'],t['ix']+t['rep'])]
        builds=[pub.fingerprint(x) for x in states]
        assert len(builds)==(1 if k=='B' else 4)
        if k=='C':
            assert 3<=len(t['steps'])<=5 and all(sorted(col)==list(range(4)) for col in zip(*t['paths']))
            assert len(set(builds))==4 and max(t['distance'])>=2
            assert t['distance']==[pub.edit(x,y) for x,y in combinations(states,2)]
        if k=='A':
            assert t['paths']==[[i] for i in range(4)] and len(t['steps'])==1
            assert builds[-1]==pub.fingerprint(p)
        if k=='B':assert builds[0]==t['fingerprint'] and t['paths']==[[]]
        assert sum(map(len,a['rows']))==h['count'] and len(a['times'])==h['count']
        expected=len(t['paths'])*t['rep']
        valid=h['count'] if h['passed'] else 0
        if t['protocol']=='N' and any(j[0]=='PetrifiedToad' for j in p['native_counters']):assert not h['passed']
        if not h['passed']:losses.append(dict(seed=s,step=t['step'],group=t['group'],type=k,detail=a['failure'] or h.get('blocked')))
        conditions=[]
        for j,row in enumerate(a['rows']):
            assert len({v['enemy'] for v in row})==1
            ids=[]
            for i,z in enumerate(row):
                assert z['build']==builds[i] and z['ref']==sig(requests[j][i])
                assert z['resource']==pub.resource(p)
                assert z['proof']=='FULL' and z['net']==z['hp']-z['end']
                assert z['win'] or z['end']==0
                actual=labels8.standardize(states[i]) if t['protocol']=='N' else states[i]
                key=sig([domain_id(actual),z['enemy'],t['protocol'],*t['keys'][j]])
                ids.append(key)
                truth[(k,'death' if not z['win'] else 'heal' if z['net']<0 else 'win')]+=1
            conditions.append([row[0]['enemy'],ids])
        times=list(zip(*a['times']))
        actives.append(dict(seed=s,step=t['step'],group=t['group'],arm=k,act=t['act'],stage=draw.segment(t['t']),
            region=t['region'],kind=t['target'],protocol=t['protocol'],steps=t['steps'],paths=t['paths'],
            distance=t.get('distance',[]),builds=builds,resource=pub.resource(p),input=domain_id(p),keys=t['keys'],
            planned=expected,attempted=h['attempted'],verified=h['count'],accepted=valid,cpu=h['cpu'],
            restoration=sum(times[0]) if times else 0,execution=sum(times[1]) if times else 0,
            receipt=h['digest'],replay=h['replay'],conditions=conditions,proofs=h['counts']))
    assert sum(q['planned'] for q in actives)==v['planned']
    if phase=='training':
        assert [r[0] for r in starts]==roles()[phase][offset:offset+128]
    save(fp,dict(phase=phase,index=offset,worlds=starts,menus=members,assigned=actives,excluded=losses,branches=full,
             skips=v['skips'],physical={k+'/'+j:n for (k,j),n in truth.items()},plan=digest(draw.path_of(phase,offset))))
    print('catalog',phase,offset,len(actives),len(losses),flush=True)
def main(task,phase):
    assert task=='audit' and phase in ('training','dev','panel','probe')
    with mutex('catalog-'+phase):
        for p in sorted((U/'plans'/phase).glob('*.gz')):
            safe()
            if phase in ('training','dev') and not (U/'complete'/phase/(p.stem+'.json')).exists():continue
            inspect(phase,int(p.stem),phase in ('training','probe'))
if __name__=='__main__':run(main)
