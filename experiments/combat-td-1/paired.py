"""Versioned study lanes. All Model/C/B and quotation checks remain in native22/ACT2-1."""
from night import *
from rp_probe import nv,engines,runtime,Trace
from library import digest,split,Writer
from multiprocessing.util import Finalize
import root_eval as rr
import traceback
COLD=JOB/'training/cold.json'
HOME=X/'paired'
SELECTION=HOME/'allocation.json.gz'
ARMS=('P0','P1-MC','P1-TD')
class Versioned(nv.AdaptLab):
    def __init__(self):
        super().__init__(runtime(),*engines(),None)
        self.version='P0'
        self.calls=Counter()
        for name,ref in read(COLD)['models'].items():
            obj0=nv.p.torch.load(open_pin(ref['ckpt']),map_location='cpu',weights_only=True)
            assert obj0['identity']==dict(model=name,updates=ref['step'],seed=SEEDS[0],lock=read(COLD)['plan'])
            lane=nv.Lane('O96','compact')
            lane.sc.model.load_state_dict(obj0['weights'],strict=True);lane.sc.model.eval()
            lane.score=nv.checked_scorer(lane.score)
            self.lanes[name]=lane
    def reset_counts(self,treatment):
        super().reset_counts(treatment)
        self.calls.clear()
    def score_lane(self,message,arm,use_hard):
        act=message.get('act');room=message['room']
        assert arm=='B2-NBC'
        assert not self.treatment or act in (1,2)
        self.active_queries[f'{act}/{room}']+=1
        swap=self.treatment and act==2 and room in TIERS
        if swap:
            assert self.version in ARMS[1:] and use_hard
            self.lane_features[f'{act}/{room}']+=1
            lane=self.lanes[self.version]
        else:lane=nv.Lab.score_lane(self,message,arm,use_hard)
        k=next(k for k,v in self.lanes.items() if lane is v)
        assert k==(self.version if swap else 'B40' if use_hard else 'JB')
        self.calls[f'{k}/{act}/{room}/det']+=1
        self.calls[f'{k}/{act}/{room}/inner']+=len(message.get('chance_samples',[]))
        return lane
def setup():
    global TRACE
    nv.LAB=Versioned();Finalize(None,nv.LAB.close,exitpriority=25)
    layer=read(D/'layered-v1/artifact.json')['binary']
    assert layer['sha256']=='9acd73a9438d19b64481323a65d36c041d160493172e55a8ef625492f7b718aa'
    rr.LAYER=rr.Proof(open_pin(layer),False);Finalize(None,rr.LAYER.close,exitpriority=24)
    TRACE=Trace();Finalize(None,TRACE.close,exitpriority=30)
def select(name):
    nv.LAB.version=name
    nv.LAB.reset_counts(name!='P0')
def isolated(r,name):
    select(name)
    answer=nv.isolated(r,name!='P0')
    assert answer['certified'],answer.get('error')
    answer['version']=name;answer['lanes']=dict(nv.LAB.calls)
    w=answer['world'];s=r['seed'];start=r['start'];f,=w['settled']
    assert (name=='P0')== (not bool(answer['adapted'])) or not answer['lanes']
    if name=='P0':
        actual=r['actual']
        assert all(f[k]==actual[k] for k in ('hp','win','before','after','potions'))
        assert [v[1:] for v in f['actions']]==actual['actions']
    t=r['job']['prefix']+w['tape']
    x=TRACE.run(s,t)
    tail=x['fights'][-1]
    assert tail['entry_step']==start and tail['permanent']==r['public'] and x['end']==w['ov_end']
    assert tail['opening']==w['audit_root_public']['board']
    for k in ('entry','before','after','room','enc','hp','win','potions'):assert f[k]==tail[k],k
    assert [[k+start,b] for k,b in f['cs']]==[c[:2] for c in tail['cs']]
    assert [[k+start,a,txt] for k,a,txt in f['actions']]==tail['actions']
    return answer,tail
def physical(item,name):
    r=item['candidates'][0]
    assert r['id']=='deployed'
    s=item['step'];j=item['natural_step']
    assert item['job']['prefix']==name['tape'][:s]
    assert r['path']==name['tape'][s:j+1]
    f=next(v for v in name['settled'] if v['entry_step']==item['start'])
    assert dict(f['cs'])[j]==r['endpoint']
def prepare(item):
    select('P0')
    return rr.prep(item)
def one_c(root,c,key,public,name):
    select(name)
    ans,outer,nested=rr.continuation(root,c,key,public)
    assert outer is not None,ans.get('failure')
    ans['version']=name;ans['lanes']=dict(nv.LAB.calls)
    k=len(c['path'])-1
    f=ans['settlement']
    assert f['cs'][0]==[k,c['endpoint']]
    ans['labels']=dict(H=c['endpoint']['hp'],Y=ans['Y'],loss=c['endpoint']['hp']-ans['Y'],
                       used=ans['potions']-sum(a[2].startswith('DrinkPotion') for a in f['actions'][:k+1]))
    assert ans['labels']['used']>=0
    return ans,outer,nested
def sample_keys(domain,root,n):
    keys=[rr.sample(root,'combat-data-1/'+domain,i) for i in range(n)]
    assert len(set(keys))==n and root['seed'] not in keys
    return keys
def common(root,keys):
    p,proofs=prepare(root)
    data=dict(public=p,deterministic=proofs,observations=[])
    for i,key in enumerate(keys):
        outer=[];checks=[]
        for c in root['candidates']:
            for name in (ARMS if i%2==0 else ARMS[::-1]):
                ans,req,sub=one_c(root,c,key,p,name)
                outer.append((ans,req));checks.extend(sub)
        evidence=rr.check(outer,checks)
        assert all(v['verified'] for v,q in outer)
        data['observations'].append(dict(key=key,results=[v for v,q in outer],proof=evidence))
    return data
def slate(root):
    c,*others=root['candidates']
    assert c['id']=='deployed'
    eligible=[v for v in others if v['endpoint']!=c['endpoint']]
    return dict(root,candidates=[c]+sorted(eligible,key=lambda v:digest(['data1.alternative',root['id'],v['path']]))[:1])
