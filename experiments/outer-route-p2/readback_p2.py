"""After each closed block, use a separate native reader, plus checks over public menus and body receipts."""
from common_p2 import *
from run_p2 import bounded
from audit_or import inspect,check_decisions,Observe,summarize_entry,boss_forms
from collections import Counter
FORMS=boss_forms()
def audit(src,reader):
    records=[];entries=[];changes=[];menus=[]
    for s,arm,h,size,*_ in load(src)['rows']:
        dest=O/'confirm'/f'{s}-P2.gz'
        assert arm=='P2' and dest.stat().st_size==size and digest(dest)==h
        a=load(dest)
        inspect(a,s,arm)
        w=a['world']
        x=reader.get(a)
        for f,y in zip(x['fights'],w['settled'],strict=True):
            assert f['before'][0]==y['entry'] and f['post'][0]==y['hp']
        camps,moves,flips,modes=check_decisions(a)
        assert [(u['step'],u['picked']) for u in moves]==[(v['i'],v['node']) for v in x['rooms']]
        changes.append([s,flips])
        queries={q['step']:q for q in a['query']}
        hist=[]
        for r in w['rows']:
            t=r['step']
            if t not in queries:continue
            q=queries.pop(t)
            # Rebuild only the public input for later pure policy parity.
            hist.append(dict(step=t,public=r['ov_pre'],decision=r['ov'],legal=r['menu'],mask=r['mask'],
               nodes_idx=r['pre']['map'],boss=q['boss'],after=q['after'],
               seen=[[f['floor'],f['room'],f['enc']] for f in x['fights'] if f['i']<t]))
        assert not queries
        menus.append([s,hist,w['maps'],a['model_requests']])
        by={z['boss']:z for z in w['settled'] if z['room']=='Boss'}
        reach={}
        for m in w['od_entries']:
            i=m['act'];assert i not in reach
            b=summarize_entry(w,m,by,FORMS)
            reach[i]=b['win']
            entries.append(dict(seed=s,act=i,receipt=h,tape_end=m['step']+1,**b,
                up=sum(t['level']>0 for _,t in m['deck']),relics=len(m['relics'])))
        assert all(i in reach for i in by)
        assert reach.get(2,0)==int(not x['death'])<=reach.get(1,0)
        assert all(bool(w['act2_milestones']['boss'+str(i)])==bool(reach.get(i)) for i in [1,2])
        tally=a['proof']['counts']
        row=dict(seed=s,status=a['status'],sha256=h,signature=a['signature'],region=x['end_region'],
              steps=w['steps'],fights=len(x['fights']),hard=len(w['hard']),b=tally.get('b_passed',0),c=tally.get('c_passed',0),
              cpu=a['cpu'],ns=a['od_ns'],planned=sum(v['reason']=='planned' for v in a['model_requests']),
              calls=len(a['model_requests']),fallback=sum(v['reason'] not in ('planned','single') for v in a['model_requests']))
        for i in [1,2]:
            rr=[m for m in x['rooms'] if m['act']==i]
            ff=[f for f in x['fights'] if f['act']==i]
            ca=[c for c in camps if c['act']==i]
            fields=dict(reach=int(i in reach),clear=reach.get(i,0),elite=sum(f['room']=='Elite' for f in ff),
                won_elite=sum(f['room']=='Elite' and f['win'] for f in ff),camp=sum(m['room']=='RestSite' for m in rr),
                rest=sum(c['choice']=='Rest' for c in ca),smith=sum(c['choice']=='Smith' for c in ca),
                route_switch=sum(j==i and k=='route' for j,t,k,*_ in flips),
                rest_switch=sum(j==i and k=='rest' for j,t,k,*_ in flips))
            row.update({k+str(i):v for k,v in fields.items()})
        records.append(row)
    return dict(bound=digest(src),rows=records,entries=entries,changes=changes,menus=menus)
def follow():
    with mutex('readback'),Observe() as reader:
        cfg=verify_lock()
        for i in range(0,len(cfg['seeds']),cfg['block']):
            src=O/'blocks'/f'{i:04d}.json';dst=O/'audit'/f'{i:04d}.gz'
            t=time.time()
            while not src.exists():
                safe()
                if time.time()-t>540:raise TimeoutError('producer not advancing')
                time.sleep(5)
            if dst.exists():assert load(dst)['bound']==digest(src)
            else:
                safe()
                data=audit(src,reader)
                save(dst,data)
                print('readback',i+len(data['rows']),time.strftime('%T'),flush=True)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        follow()
    else:sys.exit(bounded('readback'))
