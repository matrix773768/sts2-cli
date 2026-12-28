"""External-ticket P on the unmodified KERNEL-2 executable.
Switch the environment at step zero; do not force any actions.
No key enters pc or the search settings. Compare independently to paired G3.
"""
from anchor3 import *
from host3 import Host
def conditional(host,r,physical,key):
    from clocks8 import stamp,duration
    c=host.c;cfg=host.cfg[0]
    data=coords(r)
    pos,act,enc,hp,_,floor,_=get(B/f"arrival/arrive/{r['index']}.gz")['fights'][r['slot']]
    assert pos==len(data['prefix']) and act==1
    lab=c.lab;live=lab.live;nv=live.nv;engine=nv.LAB
    orig=dict(floor=floor,enc=enc[0],room=enc[1],boss=enc[2])
    lab.pc=cfg;live.paired.select(live.W)
    engine.co=('ALL',96,live.TAG);engine.extract={}
    engine.arm='L';engine.od_inputs=[];engine.od_cost=0
    if cfg.get('identity'):
        import poidentity
        engine.co=poidentity.hard(cfg,live.TAG)
    j=nv.fight_job(data['seed'],data['prefix'],orig)
    q=dict(j,task='A',outer_query=dict(tp8_natural=True,prefix=data['prefix']),por_entry=True,act2_run=True,
        act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
    del q['prefix']
    if key:q.update(resalt_at=0,resalt_key=key)
    host.end=None
    start=stamp()
    w,z=engine.run(q,'B2-NBC')
    clock=duration(start,host.end)
    assert w['por']['cap']==192 and w['por']['counts'][0]==0 and not z['invalid']
    assert w['status']in ('BattleVictory','Death') and all(v['stats']['steps']<=192 for v in w['search_log'])
    assert w['steps']==len(w['tape']) and w['world']==r['seed']
    if cfg.get('identity'):poidentity.check(w,cfg)
    st,=w['settled']
    seq=physical(**data,ticket=key,actions=w['tape'])
    assert seq[0]['board']==w['audit_root_public']['board'] and seq[0]['deck']==w['audit_root_public']['deck']
    assert seq[0]['board']['hp']==hp and seq[-1]['settled']==st['hp']
    assert all(st[k]==v for k,v in orig.items()) and st['entry']==hp
    paid=[f['paid'] for f in seq[1:]]
    details=[f['detail'][i]for f,i in zip(seq[:-1],w['tape'],strict=True)]
    return dict(arm='P',loss=sum(max(0,x-y)for row in paid for x,y in row),drink=sum(m.startswith('DrinkPotion')for m in details),
        tape=w['tape'],moves=details,events=paid,settled=st['hp'],death=w['status']=='Death',clock=clock,proof='independent paired observer',
        roots=len(w['search_log']),world=sha(lab.encode([w['tape'],st])))
def check(label):
    t=base();h=t.b.Price();p=Host('n1')
    try:
        for i in [0,2,4,5,7,22]:
            r=get('tune.gz')['rows'][i]
            for j in range(3):
                z=conditional(h,r,p,ticket(r,j))
                if not j and i<6:
                    q=get(f'p1/{i}.gz')
                    assert all(z[k]==q[k]for k in ['tape','events','loss','drink','settled'])
                print(i,j,z['loss'],z['settled'],z['clock']['wall']/1e6)
                save(f'{label}/{i}-{j}.gz',z)
    finally:h.engine.close();p.close()
if __name__=='__main__':check(sys.argv[1])
