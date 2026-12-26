"""Joined public applicability table. No imputation for protected ranks."""
from portfolio5 import *
from coverage5 import survey
import evidence5
def join(write):
    initial=survey(('dev','transfer'));assert len(initial)==8192
    q=read(J/'coverage/cold-portfolio.gz')
    assert q['code']==hashfile(HOME/'expread5.py')
    cold={x['k']:x for x in q['rows']};assert len(cold)==109
    ranks={w['rank']:w for dom in ['dev','transfer']for w in cohort(dom)}
    layers=evidence5.real_table()
    trials=[]
    for path in (J/'reach/external').glob('*/*/result.json'):
        z=evidence5.norm(path);k=int(z['key'].split('-')[1]);assert z['root']==sha(raw(real(k,'transfer')))
        layers.setdefault(k,[]).append(z)
    details=[];proofs=[];table=[]
    for r in initial:
        z={k:r[k]for k in ['entry','rank','room','source','encounter','donor','domain','status','reason']}
        z.update({k:''for k in 'before missing enemy deck other enemy_deck union joint finite agent executed cold_replay checks proven'.split()})
        if r['status']!='known':
            table.append(z);continue
        k=r['rank'];w=ranks[k];y=cold[k];a=w['agent'];dom=w['domain']
        assert w['source']==r['initial']
        z.update({name:w[name]for name in 'missing enemy deck other enemy_deck union joint finite agent'.split()})
        z.update(before=r['missing'])
        ref=J/f'realpw/{dom}/{k}.gz';assert hashfile(ref)==y['pw']
        receipts=read(ref)['receipts']
        chosen=record(k,dom,a);assert hashfile(chosen)==y['hash']
        row=dict(rank=k,domain=dom,room=r['room'],donor=r['donor'],formation=w['formation'],agent=a,pw=y['pw'],opening=y['initial'],
             **{f'{tag}_{key}':receipts[tag][key]for tag in 'PW'for key in ('loss','dead')},
             terminal_loss='',dead='',moves='',cpu_ms='',wall_ms='',process_peak='',checks='',source='',proof='',lo='',up='')
        if a!='none':
            stats=y['rows'];assert stats and stats[0][0]=='chosen'
            v=read(chosen)
            b=v if a in ('fixed','finite')else v['first']
            row.update(terminal_loss=stats[0][1],dead=stats[0][2],moves=stats[0][3],cpu_ms=b['cpu']/1e6,wall_ms=b['wall']/1e6,
                process_peak=b['peak'],checks=len(stats)-1,source=hashfile(chosen))
            z.update(executed=1,cold_replay=1,checks=len(stats)-1)
            if a in ('fixed','finite'):
                arr=sorted(layers[k],key=lambda x:(x['depth'],x['source']))
                for t in arr:
                    if not t['signature']:continue
                    p=J/t['source'];assert hashfile(p.parent/read(p).get('file','upper.txt'))==t['signature']
                bound=evidence5.combine(arr);z['proven']=int(bound['proof']=='equal')
                row.update(proof=bound['proof'],lo=bound['lower'],up=bound['upper'])
                details+=arr
                proofs.append(dict(rank=k,domain=dom,contract=a,**bound))
            else:row.update(proof='separate')
        table.append(z);trials.append(row)
    for dom in ['dev','transfer','all']:
        rawset=[r for r in initial if r['status']=='known'and (dom=='all'or r['domain']==dom)]
        after=[r for r in table if r['status']=='known'and (dom=='all'or r['domain']==dom)]
        print(dom,len(rawset),len(set(r['donor']for r in rawset)),len(set(r['donor']for r in after if r['joint'])))
        for s in (rawset,after):
            print(' counts',[(t,sum(r.get(t)or 0 for r in s))for t in 'enemy deck other enemy_deck union joint executed proven'.split()],Counter(0 if r['missing']=='-'else min(4,len(r['missing'].split('|')))for r in s))
        totals=[u for u in trials if (dom=='all'or u['domain']==dom)and u['agent']!='none']
        print(' sums',[(t,sum(u[t]for u in totals))for t in 'P_loss W_loss terminal_loss P_dead W_dead dead'.split()])
    for a in ('fixed','defer','blade','finite'):
        rows=[v for v in trials if v['domain']=='dev'and v['agent']==a]
        print(a,len(rows),[sum(r[t]for r in rows)for t in ['P_loss','W_loss','terminal_loss']])
    if write:
        sub,_=evidence5.subsets();sheet('SUBSETS',sub)
        sheet('COVERAGE',initial);sheet('COVERAGE-AFTER',table);sheet('REAL',trials)
        sheet('REAL-BOUNDS',proofs);sheet('REAL-LAYERS',details)
        publish('BUNDLES.json',dict(dev_only=read(J/'coverage/rank.json'),all_before=spec.coverage(initial),all_after=spec.coverage(table)))
if __name__=='__main__':join(sys.argv[1]=='publish')
