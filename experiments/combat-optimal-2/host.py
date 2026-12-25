from base import *
def boot(path,label='v1'):
    global c,bb,live,nv,engine
    os.environ['OPTIMAL_2']='1'
    sys.path.insert(0,str(R/'experiments/combat-kernel-1'))
    import common25 as c,bench25 as bb
    c.K=c.DL=bb.K=K
    c.prep(path,read(K/f'build/{label}/meta.json')['binary'],dict(adapter=label))
    c.boot(path)
    live=c.lab.live;nv=live.nv;engine=nv.LAB
def play(seed,name):
    cfg=bb.config('P'if name=='P'else'RC',False)
    live.paired.select(live.W);engine.co=c.eng.poidentity.hard(cfg,live.TAG);engine.extract={}
    engine.arm='L';engine.od_inputs=[];engine.od_cost=0
    j=nv.fight_job(seed,[],dict(enc=IDS[seed%8],room='Normal'if seed%8==7 else 'Weak',floor=1,boss=0,act=1))|dict(act=1)
    q=dict(j,task='A',outer_query=dict(tp8_natural=True,prefix=[]),por_entry=True,act2_run=True,act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
    del q['prefix']
    c.lab.pc=dict(cfg,nframes=True)
    t=time.perf_counter();cpu=live.arena.cpu()
    w,r=engine.run(q,'B2-NBC')
    z=dict(wall=time.perf_counter()-t,cpu=live.arena.cpu()-cpu,ns=engine.policy_ns)
    c.eng.poidentity.check(w,cfg)
    return orjson.loads(c.lab.encode(w)),z
if __name__=='__main__':
    import inspect
    path=K/'pilot'/sys.argv[1];boot(path)
    print(inspect.getsource(nv.fight_job),bb.config('P'),bb.config('RC'),flush=True)
    for a in ['P','W']:
        w,z=play(0,a);print(w.keys(),z,w['status'],str(w.get('tape'))[:300],flush=True)
        put(path/(a+'.gz'),w)
