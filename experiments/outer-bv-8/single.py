"""Assays keep the natural A-mode O96/B/C rules and stop after the first physical combat."""
from bv import *
import gc,traceback
from collections import Counter
from functools import lru_cache
from multiprocessing.util import Finalize
def binaries():
    refs={}
    for n in ['live2','proof1']:
        b=load(U/'assay'/n/'build.json')
        refs.update(b['bins'])
    for ref in refs.values():assert digest(A/ref['path'])==ref['sha256']
    return refs
def start():
    global co,arena,paired,lab,nv,pre,slot,proof,pid_cost,weight
    import od_live as live,act2_proof as proof
    from od_live import co,arena,paired,nv
    from monitoring import own_account as pid_cost
    spec=protect()
    refs=binaries()
    get=lambda name:A/refs[name]['path']
    work=U/'single-work'/f'{os.getpid()}-{time.time_ns()}'
    work.mkdir(parents=True)
    slot=work/'request';slot.write_bytes(b'null')
    assert not os.getenv('CD2_SLOT')
    os.environ['CD2_SLOT']=str(slot)
    arena.runtime=lambda:work
    arena.engines=lambda:(get('rep22_act2_1'),get('rep22_act2_proof'))
    class Tape(arena.Trace):
        def __init__(self):
            self.p=subprocess.Popen([str(get('retrace'))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    arena.Trace=Tape
    arena.setup({co.W:spec['value']})
    lab=nv.LAB
    weight=lab.ids[co.W]
    assert weight==spec['value_hash']
    co.install()
    ck=load(A/spec['actor']['path'])
    assert ck['hash']==spec['actor_hash'] and ck['W']==weight
    lab.co_model[live.TAG]=(ck['actor'],ck['head'])
    pre=subprocess.Popen([str(get('preflight'))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def close():
        pre.stdin.close();pre.stdout.close();pre.wait(timeout=20)
    Finalize(None,close,exitpriority=18)
    gc.disable()
def meter():return arena.cpu()+pid_cost(pre._handle)[0]
def enter(q):
    raw=orjson.dumps(q)
    pre.stdin.write(raw+b'\n');pre.stdin.flush()
    line=pre.stdout.readline()
    if not line:raise RuntimeError('preflight terminated')
    root=orjson.loads(line)
    if 'failure' in root:raise ValueError('native prefix, static reward or target rejected')
    slot.write_bytes(raw)
    trace=root['fields']['trace']
    assert trace['encounter']==q['enc'] and root['fields']['enc'][0]==q['enc']
    source=trace['source'];entry=root['entry']
    assert source['act']==entry['act']==1+int(q['act2_standard'])
    assert trace['entry_hp']==(source['max'] if q['hp']=='full' else source['hp'])
    for k in ('deck','instances','max','gold','floor','belt','act','region'):
        assert source[k]==entry[k],(k,source[k],entry[k])
    pot=[(s,k) for s,k in zip(source['potion_slots'],source['potions']) if q['hp']=='actual' or k=='FairyInABottle']
    assert list(zip(entry['potion_slots'],entry['potions']))==pot
    if q.get('rp6'):
        steps=trace['draft']['audit']
        assert len(steps)==len(q['rp6']['items'])
        for m,v in zip(steps,q['rp6']['items']):
            assert m['step']==v['step'] and m['pick']==v['pick'] and len(m['checks'])==4
            assert all(x['adjacent'] for x in m['checks'])
    return root
def fight(q,root):
    seed=q['seed']
    paired.select(co.W)
    lab.co=('ALL',96,26121911);lab.extract={}
    job=nv.p.full(seed,infer=True,extended=True,record=True,ov_record=True,ov_epsilon=0,ov_control=False,
                  act2_run=True,act2_chance=True,bv8_one=True,audit_root_public=True)
    w,info=lab.run(job,'B2-NBC')
    assert info['invalid']==0 and not w['rows']
    assert w['audit_root_public']==dict(board=root['opening'],menu=root['legal'],masked=root['mask'],deck=root['entry']['deck'])
    assert w['status'] in ('BattleVictory','Boss1Clear','Boss2Clear','Death'),w['status']
    f,=w['settled']
    assert f['entry_step']==0 and f['enc']==q['enc'] and f['entry']==root['opening']['hp']
    assert w['ov_fights'][0]['entry']==root['entry'] and len(w['tape'])==w['steps']
    assert w['tape']==[a[1] for a in f['actions']] and f['win']==(w['status']!='Death')
    audit=proof.actual_tape(lab,seed,w)
    counts,_=proof.conditional_proof(lab,seed,w,info,audit,lambda k,x:True)
    for k in 'bc':assert counts.get(k+'_submitted',0)==counts.get(k+'_passed',0)
    x=paired.TRACE.run(seed,w['tape'])
    t,=x['fights']
    assert t['permanent']==root['entry'] and x['end']==w['ov_end'] and t['opening']==root['opening']
    assert t['actions']==f['actions'] and [a[:2] for a in t['cs']]==f['cs']
    for k in ('entry','before','after','room','enc','hp','win','potions'):assert f[k]==t[k],k
    for z in w['search_log']:
        if 'co' in z:
            assert root['entry']['act']==2 and f['room'] in ('Elite','Boss')
            assert z['co']['actor']==26121911 and z['co']['limit']==96 and z['stats']['steps']<=96
    tr=root['fields']['trace']
    settled=f['hp'] if f['win'] else 0
    return dict(win=f['win'],end=settled,opening=f['entry'],spent=f['potions'],hp=tr['entry_hp'],net=tr['entry_hp']-settled,
        tape=w['tape'],hash=w['hash'],entry=sig(root),proof='FULL',counts=counts,lanes=dict(lab.calls),
        boundary=sig(x),actual=sig(audit),proofs=sig(nv.without_times([info['b_receipts'],info['c_receipts']])))
def sample(phase):
    import od_models
    from OuterRoute.policy import P2
    idx=roles()['engineering'][0]
    a=load(U/'parity'/f'{idx}-L.gz')
    w=a['world']
    for act in [1,2]:
        rows=[x for x in w['rows'] if x['ov_pre']['act']==act and x['step'] in {m['step'] for m in a['model_requests'] if m['reason']=='candidate'}]
        p=rows[0]['ov_pre']
        region='Hive' if act==2 else p['region']
        mix=P2().pools.mixture(p,[[f['floor'],f['room'],f['enc']] for f in w['settled'] if f['entry_step']<rows[0]['step']])
        boss=next(z['boss'] for z in a['query'] if z['step']==rows[0]['step'])
        enc=[(mix['Weak'] or mix['Normal'])[0][0][0],od_models.ALL[region][0],boss]
        for j,e in enumerate(enc):
            items=[]
            for i,r in enumerate(rows[:[1,0,3][j]]):
                k=r['step']
                items.append(dict(step=k,act=act,gap=[] if not i else w['tape'][rows[i-1]['step']:k],pick=i))
            q=dict(bv8=True,seed=2111100000+act*10+j,origin=idx,prefix=w['tape'][:rows[0]['step']],enc=e,key=8800320321+act*10+j,
                   hp='actual' if j==1 else 'full',act2_standard=act==2)
            if items:q['rp6']=dict(domain='bv8',adjacent=True,items=items)
            t=time.perf_counter()
            root=enter(q)
            z=fight(q,root)
            print(act,e,z['counts'],z['net'],time.perf_counter()-t,flush=True)
            save(U/phase/f'{act}-{j}.gz',dict(q=q,root=root,result=z))
def main(phase):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(1,initializer=start) as proc:proc.submit(sample,phase).result()
if __name__=='__main__':run(main)
