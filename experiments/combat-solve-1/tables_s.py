from frozen import *
from statistics import mean,median
def timing(y):
    returned=y['time'];e=returned['after'][2]-returned['before'][2]
    return dict(n=len(y['reps']),cold_ns=median(y['reps']),cpu_ns=returned['cpu']/len(y['reps']),engine_ns=e/len(y['reps']),
                wall_ns=returned['wall']/len(y['reps']),reprice_cpu_ns=y['both']['cpu'])
def main():
    locked();roots=inputs()
    rows=[];cases=[];panels=[];dur=[];pilot=[];compare=[]
    p0={(t['id'],t['variant']):t for t in csv.DictReader(open(PILOT/'detail.csv',encoding='utf-8-sig'))}
    r0={r['id']:r for r in csv.DictReader(open(D5/'ROOTS.csv',encoding='utf-8-sig'))if r['arm']=='C1'}
    for n,r in roots.items():
        group='held'if n.startswith('U')else 'legacy'
        g,h,b,e,d=r['st']
        identity=dict(id=n,group=group,living=sum(x>0 for x in g[1:3]),enemy=r['i'],deck='RB'if r['mask']==12 else 'R')
        vec=lambda v:' '.join(map(str,v))
        cases.append(dict(identity,g=vec(g),h=vec(h),b=vec(b),e=e,d=d,hp=r['hp'],public=r['public']))
        f=read(Zs/f'curve/{n}-full.gz')['cold']
        if group=='legacy':
            lo,hi=[float(F(r0[n][k]))for k in ('Vlo','Vhi')]
            assert lo-1e-8<=f['estimate']<=hi+1e-8
        for arm in ['full','J','T1','H8','J25','T25','J75','T75','T8']+(['J3','H']if group=='legacy'else []):
            z=read(Zs/('chance'if arm=='T8'else 'curve')/f'{n}-{arm}.gz')
            a=z['cold'];q=z['check'];assert a['path'] and q['path']==a['path'] and z['public']==r['public']
            diff=f['menu'][a['path']]-f['estimate']
            opened=q['unresolved']
            if opened:
                res=read(Zs/f'law/{n}-{arm}.gz')
                assert F(res['unfinished'])>0
            gap=q['policy']-f['estimate'] if not opened else ''
            if not opened:assert gap>=diff-1e-8 and diff>=-1e-8
            row=dict(identity,arm=arm,cfg=vec(z['cfg']),first=a['path'],estimate=a['estimate'],full=f['estimate'],firstQ=f['menu'][a['path']],
                     first_regret=diff,paid_prefix=q['policy'],unfinished=opened,policy=''if opened else q['policy'],regret=gap,
                     actions=q['steps'],**timing(z))
            for k in 'states menus picks edges hits menu_hits deals offered kept solo contested wide root_calls'.split():row[k]=a[k]
            for k in 'offline_ns played replan extra_states extra_hits extra_edges'.split():row[k]=q[k]
            rows.append(row)
            code={'J25':'J-25','J75':'J-75'}.get(arm,arm)
            if (n,code)in p0:
                base=p0[n,code]
                pilot.append(dict(id=n,arm=arm,segment_equal=int(base['path']==a['path']),estimate_delta=a['estimate']-float(base['estimate']),
                    value_delta=q['policy']-float(base['loss']),edge_delta=a['edges']-int(base['edges'])))
        for k in ['T0','T2']:
            path=Zs/f'curve/{n}-{k}.gz'
            if not path.exists():continue
            z=read(path);a=z['cold'];q=z['check'];assert not q['unresolved']
            compare.append(dict(id=n,arm=k,first=a['path'],regret=q['policy']-f['estimate'],edges=a['edges'],states=a['states'],**timing(z)))
        for run in read(Zs/f'pairedtime/{n}.gz'):
            t=run['time'];ns=run['ns']
            dur.append(dict(identity,arm=run['arm'],rep=run['rep'],n=len(ns),cold_ns=median(ns),cpu_ns=t['cpu']/len(ns),
                         engine_ns=(t['after'][2]-t['before'][2])/len(ns),wall_ns=t['wall']/len(ns)))
    for g in ['legacy','held']:
        for life in (0,1,2):
            allrows=[z for z in rows if z['group']==g and (life==0 or z['living']==life)]
            excl={z['id']for z in allrows if z['unfinished']}
            jr={z['id']:z['regret']for z in allrows if z['arm']=='J'}
            for a in dict.fromkeys(row['arm']for row in allrows):
                actual=[z for z in allrows if z['arm']==a]
                joint=[z for z in actual if z['id']not in excl]
                worst=max(joint,key=lambda z:z['regret'])
                slow=max(actual,key=lambda z:z['cold_ns'])
                v=dict(group=g,living=life,arm=a,n=len(actual),open_n=sum(z['unfinished']>0 for z in actual),common=len(joint),
                       first_mean=mean(z['first_regret']for z in actual),first_hits=sum(z['first_regret']<1e-7 for z in actual),
                       mean=mean(z['regret']for z in joint),worst=worst['id'],max=worst['regret'],slow=slow['id'],max_ms=slow['cold_ns']/1e6,
                       wins=sum(z['regret']<jr[z['id']]-1e-7 for z in joint),losses=sum(z['regret']>jr[z['id']]+1e-7 for z in joint))
                for k in 'cold_ns cpu_ns engine_ns wall_ns offline_ns reprice_cpu_ns states edges picks offered kept hits extra_states extra_edges wide'.split():
                    v[k]=sum(z[k]for z in actual)
                panels.append(v)
    for k,x in [('ROOTS',rows),('SUMMARY',panels),('TIMING',dur),('STATES',cases),('PILOT',pilot),('TUNING',compare)]:
        table(Ds/(k+'.csv'),x)
    print('pilot',len(pilot),sum(not v['segment_equal']for v in pilot),max(abs(v['value_delta'])for v in pilot),max(abs(v['edge_delta'])for v in pilot))
    for v in panels:
        if not v['living'] or v['arm']in ('J','T1'):
            print(v['group'],v['living'],v['arm'],v['common'],v['open_n'],round(v['mean'],5),v['worst'],round(v['max'],4),v['wins'],v['losses'],round(v['cold_ns']/1e6,1))
if __name__=='__main__':main()
