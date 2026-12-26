from fixed_s5 import locked5
from batch_s5 import *
from collections import defaultdict
def reports():
    locked5()
    panel_map={r['rank']:r for r in panel()}
    b0=read(Z/'b0.gz');b1=read(Z/'quotes/b1-all.gz')
    q0={x['key']:x for k in ['primary','reserved']for x in read(Z/f'quotes/b0-{k}.gz')}
    movement=[];fights=[];quoted=[];changes=[];domains=[];gains=[];reasons=[];costs=[]
    roster=parent()
    for r,x,y in zip(roster,b0,b1,strict=True):
        v=y['domain'];g=x['key']
        assert r['rank']==x['rank']==y['rank']and y['key']==g
        pair=q0[g]
        a,b,c=int(r['stage']!='deny'),int(not x['blocks']),int(not v['blocks'])
        first=y.get('quote');rec=panel_map.get(r['rank']);full='';case_id=''
        if rec:
            case_id=rec['case']
            t=read(Z/f'cold/b1/{case_id}.gz')
            z=read(Z/f'final/b1/{case_id}.gz')['D']
            full=int('failed'not in t)
            assert full and c and first and 'path'in first
            qs=z['quotes'];counts=t['counts'];ref=t['refs']['D']
            fights.append(dict(case=case_id,id=g[:16],role=rec['role'],target=rec['target'],room=r['room'],enc=r['enc'],
                r4=a,b0=b,b1=c,full=full,dead=z['dead'],loss=z['loss'],actions=len(z['tape']),quotes=len(qs),sides=len(t['sides']),
                choices=counts.get('choice',0),post=counts.get('post',0),rolls=len(t['rolls']),drink=ref['drink'],discard=ref['discard'],
                fight_me=t['chosen'].get('FightMe',0),second_drink=sum(s['action']in (87,94,95,96,97)for s in z['states']),
                edges=sum(d['edges']for d in qs),fast=sum(d['fast']for d in qs),truncated=sum(d['truncated']for d in qs),
                unseen=sum(d['unseen']>0 for d in qs),outside=sum(d['real_outside']for d in qs),open=sum(d['open']for d in qs),
                cpu_ns=z['cpu'],native_ns=z['physical'],wall_ns=z['wall'],extras='|'.join(r['extra']),pots='|'.join(r['pots']),
                played=json.dumps(t['chosen'],sort_keys=True,separators=(',',':')),cold=hashfile(Z/f'cold/b1/{case_id}.gz')))
            for j,q in enumerate(qs):
                quoted.append(dict(case=case_id,n=j,**{k:q[k]for k in ('value','nodes','edges','fast','open','truncated','discarded','barriers','turns','unseen','den','real_outside','ns')}))
        movement.append(dict(id=g[:16],room=r['room'],r4=a,b0=b,b1=c,quote=int(bool(first and 'path'in first))if c else '',full=full,blocks='|'.join(v['blocks'])))
        changes.append(dict(id=g[:16],case=case_id,r4_stage=r['stage'],r4_first=r['why'],old_bind=int(x['bind']),old_gaps='|'.join(x['gaps']),
           b0_static=int(x['static']),b0_menu=b,b0_quote=int('path'in pair.get('quote',{}))if b else '',b0_blocks='|'.join(x['blocks']),
           b0_binding='|'.join(map(str,x['error'])),b1_static=int(v['static']),b1_menu=c,b1_binding='|'.join(map(str,v['error'])),classes=v['classes'],legal=v.get('legal','')))
    results=sorted(fights,key=lambda r:r['case'])
    for room in ['Weak','Normal','all']:
        pick=[i for i,r in enumerate(roster)if room in (r['room'],'all')]
        for tag in ('r4','b0','b1'):
            ok=[i for i in pick if movement[i][tag]]
            allowed={roster[i]['donor']for i in ok}
            prev='b0'if tag=='b1'else 'r4'
            gained=[i for i in ok if not movement[i][prev]]
            donors={roster[i]['donor']for i in gained}
            previous={roster[i]['donor']for i in pick if movement[i][prev]}
            domains.append(dict(room=room,version=tag,n=len(pick),static=sum(changes[i][tag+'_static']for i in pick)if tag!='r4'else len(ok),menu=len(ok),donors=len(allowed),
                gain=len(gained),gain_donors=len(donors),new_donors=len(donors-previous),lost=sum(1 for i in pick if movement[i][prev]and not movement[i][tag]),
                first_quote=sum(int(changes[i]['b0_quote']if tag=='b0'else movement[i]['quote'])for i in ok)if tag!='r4'else '',
                full=sum(int(movement[i]['full']or 0)for i in pick)if tag=='b1'else ''))
        for ver in ('b0','b1'):
            sets=[d['blocks']for d in b0]if ver=='b0'else [d['domain']['blocks']for d in b1]
            incidence=Counter(k for i in pick for k in sets[i])
            single=Counter(sets[i][0]for i in pick if len(sets[i])==1)
            donors=defaultdict(set);already={roster[i]['donor']for i in pick if not sets[i]}
            for i in pick:
                if len(sets[i])==1:donors[sets[i][0]].add(roster[i]['donor'])
            for k,n in incidence.most_common():
                gains.append(dict(room=room,version=ver,code=k,hits=n,only=single[k],donors=len(donors[k]),new_donors=len(donors[k]-already)))
            for k,n in Counter(tuple(sets[i])for i in pick if len(sets[i])>1).most_common():
                if n>=3:reasons.append(dict(room=room,version=ver,blocks='|'.join(k),n=n))
    limits=[]
    for k in sorted({k for v in b0 for k in v['gaps']}):
        hit=[i for i,z in enumerate(b0)if k in z['gaps']]
        def s(code):return sum(movement[i][code]for i in hit)
        limits.append(dict(old=k,n=len(hit),prior=sum(roster[i]['why']=='prior'for i in hit),r4=s('r4'),b0=s('b0'),b1=s('b1'),
            survivors='|'.join(v+':'+str(n)for v,n in Counter(z for i in hit for z in b1[i]['domain']['blocks']).most_common(4))))
    for t in read(Z/'perf.gz'):
        for task in ('static','quote','full'):
            batch=t[task]if task=='full'else[t[task]];reps=batch[0].get('reps',1)
            costs.append(dict(version=t['tag'],order=t['round'],work=task,reps=reps,roots=t['roots']if task=='quote'else 6,**{k:round(sum(r.get(k,0)for r in batch)/reps/1e6,4)for k in ('wall','cpu','physical','worker')}))
    for n,t in [('MOVEMENT',movement),('GATES',changes),('SCOPE',domains),('BLOCKS',gains),('JOINT',reasons),('PARENT',limits),('BATTLES',results),('QUOTES',sorted(quoted,key=lambda v:(v['case'],v['n']))),('COST',costs)]:
        print(n,len(t));csv5(D/(n+'.csv'),t)
if __name__=='__main__':reports()
