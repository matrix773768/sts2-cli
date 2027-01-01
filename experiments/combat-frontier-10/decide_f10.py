"""First-pass timing determines the predeclared ordinary control. No hard-panel outcomes used."""
from lab10 import *
def deploy():
    verify('PREDICT')
    manifest=get(H/'matches/pilot10/order.json')
    assert get(H/'firstcheck0.json')['stats']['tamper']==48
    assert len(rows(D/'HIDDEN.csv'))>10
    arms=manifest['arms'];rset=get(H/'pilot.gz');out=[]
    for m in arms:
        for k,(r,b)in enumerate(rset):
            t=next(t for t in get(W/'firstcheck'/(r['id']+'.gz'))['rows']if t['mode']==m)
            z=get(W/'pilot10'/m/(r['id']+'.gz'))
            sec=z['control']['whole']/1e9 if 'control'in z else z['result']['wall']
            out.append(dict(id=r['id'],cell=r['cell'],arm=m,seconds=sec,hp=t['hp'],win=int(t['hp']>0),potions=t['drinks'],
               swaps=t['counts'].get('changed',0),decisions=t['counts'].get('neural',0)))
    table('PILOT',out)
    total={m:sum(x['seconds']for x in out if x['arm']==m)for m in arms}
    ordinary=['Add10','Add5','Add2']
    within=lambda m:abs(total[m]/total['N2']-1)<=.1
    ctl='Add10' if within('Add10')else min(ordinary,key=lambda m:abs(total[m]-total['N2']))
    modes=[m for m in arms if m not in ordinary]+[ctl]
    assert len(modes)==9
    plan=dict(modes=modes,ordinary=ctl,calibration=total,source='historical DEV 154 in F9 order, no peeking; total online wall incl neural logging',
       seed=0,gate='Plan.final for two or more commitments, retains original phase shortcuts: win / incomplete / alone / none, and singleton; no abstentions on lack of planner scores',
       decision='N2 vs Plan +0.5 HP and no fewer wins. Also compare against control with same time +/-10%. Per fight 20xP. Bootstrap 10000 joint donor, equal cells. Second pass is a reversed timing repeat only.',
       collapse='If N2 improves fixed choices against Plan but not battles, cross the first eligible comparison with later decisions in a separate trial.')
    pin('FINAL',plan,[D/'PREDICT.json',D/'PILOT.csv',D/'HIDDEN.csv',H/'pilot.gz',H/'confirm.gz',H/'matches/pilot10/order.json',
         H/'firstcheck0.json',H/'permutation.json',H/'build/f8/flows.exe',H/'build/f8/q3.exe',H/'build/f8/f5.exe']+
         [E/f for f in ('arena_f10.py','bridge_f10.py','cold_f10.py','decide_f10.py','encode_f10.py','net_f10.py','flow10.py','menus_f10.py')])
    print(modes,total)
if __name__=='__main__':deploy()
