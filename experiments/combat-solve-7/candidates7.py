from survey7 import *
def public():
    pins()
    obs=[]
    marks={x['rank']:x for x in read(Z/'facts.gz')}
    for r,f in stream():
        if r['rank']not in marks:continue
        t=marks[r['rank']]
        b=f['board'];dd=sorted(set(c['kind']+'+'*c['level'] for c in f['deck'] if c['kind']not in ['StrikeIronclad','DefendIronclad','Bash','AscendersBane']or c['level']))
        ench=sorted({n for c in f['deck']for n,_ in c['enchantments']})
        obs.append(dict(t,deck=dd,ench=ench,foe=r['foe'],enemies=len(b['enemies']),powers=b['powers']))
    save('public.gz',obs)
    for r in obs:
        if not r['target']:continue
        print(r['rank'],r['enemies'],','.join(r['deck']),r['ench']or '')
if __name__=='__main__':public()
