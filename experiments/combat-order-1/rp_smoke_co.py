"""Prelock sentinels on blind pilot and synthetic menus. No manual-review roots."""
from rp_extract_co import *
import copy,order_reference
def main():
    safe();order_reference.tests()
    tests=[]
    def check(name,ok):
        assert ok,name
        tests.append(name)
    def b(hp=63,en=(45,30),**kw):
        x=dict(hp=hp,max_hp=90,phase='PlayerTurnStart',enemies=[dict(hp=k,max_hp=100,kind=f'e{i}') for i,k in enumerate(en)],
            relics=[],discard=[],top=[],potions=['p'],choice=None)
        x.update(kw);return x
    order=lambda a,c:orient(token(a),token(c))
    a=b();v=b(en=(39,30))
    check('direct',order(v,a)==(1,'H',6,0))
    check('mixed',order(b(en=(40,31)),a)=='trade')
    check('trade',order(b(60,(39,30)),a)=='trade')
    for name,c in [('top',b(top=['a'])),('potion',b(potions=[])),('summon',b(en=(44,30,1))),('choice',b(choice=1)),
                   ('phase',b(en=(40,30),revival=True)),('zero',b(en=(0,10))),('growth',b(strength=2)),('terminal',b(terminal=True))]:
        check(name,isinstance(order(c,a),str))
    check('red-skull',isinstance(order(b(44,relics=[['RedSkull',None]]),b(46,relics=[['RedSkull',None]])),str))
    check('order-M',order(b(en=(40,30),discard=['a','b']),b(discard=['b','a']))[1]=='M')
    opts=[dict(end=x) for x in [a,v]]
    for arm in ['R','RL','L','ALL']:
        for gap,expect in ((.5,1),(.51,0),(0,1)):
            check(arm+str(gap),select(arm,opts,[0,-gap],0,False,lambda p,x:[0.,1.])[0]==expect)
    check('pending',select('R',opts,[1,.99],0,True,None)[0]==0)
    check('single',select('R',opts[:1],[0],0,False,None)[0]==0)
    check('cycle',order_reference.pick([1,1],[0,1],[(0,1),(1,0)],0,'RL')==0)
    try:order_reference.pick([1],[0],[],-1,'R')
    except ValueError:tests.append('bad-index')
    else:assert False
    for path in [SI/'work',CD/'work',CEX/'work']:
        try:inside(path)
        except AssertionError:tests.append('refuse-'+path.parents[1].name)
        else:assert False
    data=obj(Z/'pilot/audit.json.gz');stats=Counter()
    for r in data['rows']:
        for v in r['answers']:
            stats.update({f:v[f] for f in ('topchange','reordered','changed_logits','b','switch')})
            stats['arm_'+v['name'].split('9')[0]]+=v['switch']
    assert min(stats[k] for k in ('reordered','changed_logits','b','switch'))>0 and data['n']==408
    historical();s=TRAIN[0]
    mod=load(read(Z/'pilot/frozen.json')['models'][0]);lab=nv.LAB
    lab.co_model[s]=(mod['actor'],mod['head'])
    count=Counter()
    for item in obj(Z/'slate.json.gz')['pilot'][:8]:
        t,r=base(item);q,x=request(t);pre=rt.pre.ask(q);rt.slot.write_bytes(packed(q))
        root=rt.job_for(q,pre);baseline=load(r['packet'])['a']
        l=baseline['world']['search_log'][0];assert l['step']==0
        capture={'0':[y['actions'] for y in l['options']]+[[l['actor']]]}
        lab.co=('A',96,s);lab.extract=capture
        a=arena.battle(root,W);c=a['world']['search_log'][0]['co']
        for v in c['menus']:
            native_check(v,c['weights'],mod['actor']);count['reloaded']+=1
            count['changed']+=int(v['u']!=v['a'])
            count['physical_duplicates']+=int(len({q.get('card') for q in v['bind'] if q.get('card')})<sum(bool(q.get('card')) for q in v['bind']))
            if not count['rejected_mask']:
                try:native_check(dict(v,mask=v['ids'][0]),c['weights'],mod['actor'])
                except AssertionError:count['rejected_mask']+=1
                else:raise ValueError('accepted illegal action')
        lab.co=('W',96,0);lab.extract={}
        w=arena.battle(root,W);same_w(baseline,w)
        root2=dict(root,job=dict(root['job'],salt=889123,rng=719303))
        w2=arena.battle(root2,W)
        x,y=[v['world']['search_log'][0] for v in (w,w2)]
        assert x['options']==y['options'] and x.get('scores')==y.get('scores') and x['actor']==y['actor']
        assert x.get('chosen')==y.get('chosen') and x.get('chance_override')==y.get('chance_override')
        count['salt']+=1
        count['barrier']+=bool(x.get('prefixes'))
    assert min(count[k] for k in ('changed','physical_duplicates','barrier','rejected_mask'))>0
    print(stats,count,flush=True)
    print(put(Z/'smoke.json',dict(tests=tests,pilot=stats,actor=count,seed=s,base=mod['initial'])))
if __name__=='__main__':main()
