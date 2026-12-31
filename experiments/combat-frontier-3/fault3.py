from journey3 import *
def faults():
    g=fac.data('recheck/later.gz')['cases'][16];r=g['r']
    out=[]
    with fac.closing(Planner('bridge',W/'fault2.log'))as h:
        for row in rows(PREV/'UNSCORED-MISSING.csv'):
            old=fac.OUT/row['trace'];d=get(old)
            assert d['step']==len(d['tape'])==25
            req=dict(**port.req(r),at=g['at'],ticket=int(row['ticket']),force=d['tape'],save=True,stop=26,check=True,options=dict(layers=2,scenes=2))
            y=h.ask(req)
            assert y['tape'][:25]==d['tape']
            a=y['log'][25]['state'][0];delta=[k for k in a if a[k]!=d['actual'].get(k)]
            print(delta,[x['kind']for x in a['discard']][-4:],y['checks'])
            assert not delta and y['checks']==1
            assert y['log'][24]['state'][0]==d['before']
            assert [k for k in d['reached'] if d['reached'][k]!=d['wanted'][k]]==['discard']
            assert ' '.join(c['kind'] for c in d['reached']['discard'][-3:])==row['reached']
            record(W/f"fault/{row['position']}.gz",dict(hash=digest(old),r=r,path=y))
            out.append(dict(position=row['position'],ticket=row['ticket'],step=25,discard=row['reached'],wanted=row['wanted'],same_physical=True,repeat_action=y['tape'][-1]))
    table('FAULT',out)
if __name__=='__main__':faults()
