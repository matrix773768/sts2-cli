"""Paired public relation probes, legal compact prefixes and independent FULL playback."""
from law12 import *
from review12 import model,net,torch,np
from native12 import battle,Probe
import source11 as src
from swap_f6 import paired
def selected(fp,k,s,idx=None):
    v=fp(**src.h.pv.hdr(battle(k)),actions=s,init=True)if idx is None else paired(fp,battle(k),s,*idx)
    return v
@torch.inference_mode()
def run():
    src.h.setup()
    m=model(W/'models/KB_120_full')
    challenge=defaultdict(list);pairs=defaultdict(list)
    def measure(name,k,a,b,q,what,proof,truth):
        ctx=net.static(battle(k)['public']['deck'])
        qs=[queries(u)+[q]for u in (a,b)]
        z=net.run(m,[a,b],ctx,qs);cut=net.run(m,[a,b],ctx,qs,cut=True)
        assert z['route'] is not None
        pos=[len(u['enemies'])for u in (a,b)]
        rec=[]
        for i,u in enumerate([a,b]):
            first=pos[i];at=z['address'][i,:,first]
            rec.append(dict(state=sig(u),name=what,position=first,attention=at.tolist(),valid=bool(u['hand']or u['top']or u['bag']),
                entity=z['a'][i,first].tolist(),update=z['first'][i,first].tolist(),route=z['route'][i,first].tolist(),
                contribution=(at[:,None]*z['a'][i,first]).tolist(),
                q=list(q),response=z['f'][i,-1].tolist(),cut_f=cut['f'][i,-1].tolist(),
                hp=float(z['mu'][i,0]*80),cut=float(cut['mu'][i,0]*80)))
        assert max(abs(r['hp']-r['cut']) for r in rec)>.0002
        pairs[name].append(dict(k=k,proof=proof,records=rec,truth=truth))
    info=read(W/'review/discovery.gz');ex=read(W/'review/retrieve10.gz')
    with closing(src.h.port.Paired())as obs,closing(Probe())as pr:
        for row in ex:
            k=row['k'];pre=row['s']+[row['first']];proof=[];sides=[]
            for v in row['pair']:
                seq=pre+[v['option'],v['draw']];path=selected(obs,k,seq,row['ticket'])
                assert path[-1]['board']==v['after']['b'] and path[-2]['board']==v['b']['b']
                z=path[-1]['board'];m0=path[-2]['board'];kind=v['card']
                assert kind==m0['top'][0]['kind']and kind in [c['kind']for c in row['root']['b']['discard']]
                assert v['can']==any(action(z,u)==kind for i,u in enumerate(v['after']['m'])if i!=v['after']['masked'])
                sides.append([m0,z]);proof.append([seq,row['ticket'],kind,v['can'],sig(path[-1])])
            q=Q(3,'pay',subject=row['pair'][0]['card'],unit='indicator')
            assert proof[0][3]and not proof[1][3]
            a,b=sides[0];x,y=sides[1]
            flags=[int(any(action(z['b'],u)==q.subject for i,u in enumerate(z['m'])if i!=z['masked']))for z in [v['after']for v in row['pair']]]
            measure('ordered',k,a,x,q,'top->draw->pay',proof,flags)
            measure('retrieve',k,b,y,q,'hand after PutBack and draw',proof,flags)
        for g in ['cost','pressure','next','pending','phase','kill','three']:
            for k,s,more,expect,reason in info[g][:12]:
                path=selected(obs,k,s+more);u=path[len(s)]['board']
                if g=='next':v=path[len(s)+1]['board']
                else:v=path[-1].get('board')
                assert (expect=='terminal'and path[-1]['settled']>0)or sig(v)==expect,(g,k)
                if g=='three':
                    r=pr(k,s,2,4096)
                    assert not r['unresolved']
                    c=r['trail'][-1]['cuts'][0][0]
                    q=queries(c)[reason]
                    assert not enumerate_answers(r['nodes'],[q])[0]
                    plays=sum(f['detail'][j].startswith('PlayCard')for f,j in zip(path[len(s):],more))
                    assert plays>=3
                if g in ('pressure','cost'):
                    if g=='pressure':
                        assert pressure(u)!=pressure(v)
                        q=Q(5,'pressure',unit='incoming',stop='kill or terminal')
                        truth=[pressure(u),pressure(v)]
                    else:
                        q=Q(1,'joint',block=5)
                        t=[pr(k,z,2,1024)for z in (s,s+more)]
                        if any(d['unresolved']for d in t):continue
                        q=q._replace(depth=2)
                        truth=[int(bool(enumerate_answers(p['nodes'],[q])[0]))for p in t]
                    measure(g,k,u,v,q,reason,[s,more],truth)
                else:challenge[g].append(dict(k=k,pre=s,moves=more,begin=sig(u),end=expect,why=reason,full=sig(path[-1])))
        for f in sorted((W/'exact').glob('active*.gz')):
            r=read(f);k=r['k'];s=r['prefix'];seq=s+[r['act']];seen=set()
            for d in r['support'].values():
                path=selected(obs,k,seq,(len(s),d['key']))
                assert path[-1]['board']==d['nodes'][0]['b']
                seen.add(sig(path[-1]['board']))
            assert len(seen)==len(r['support'])>=2
            challenge['active'].append(dict(k=k,pre=s,act=r['act'],full=sorted(seen)))
    print('pairs',{k:len(v)for k,v in pairs.items()},'challenge',{k:len(v)for k,v in challenge.items()})
    for v in challenge.values():assert len(v)>=8
    assert len(challenge)==6 and len(pairs)==4
    for v in pairs.values():assert len({sig([a['state']for a in z['records']])for z in v})>=8
    save(W/'review/relations.gz',dict(pairs=pairs,challenge=challenge))
if __name__=='__main__':run()
