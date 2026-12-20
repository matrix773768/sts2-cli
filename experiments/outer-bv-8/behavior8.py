"""Streaming post-outcome summaries. No signals return to the dispatcher or actors."""
from bv import *
from evidence8 import *
from paired8 import PAIR,recount
from collections import Counter
from itertools import zip_longest
import draw, public8 as pub
def entry_fields(s):
    return dict(gold=s['gold'],hp=s['hp'],maxhp=s['max'],cards=len(s['deck']),up=sum(c['level']>0 for c in s['deck']),
        enchanted=sum(bool(c['enchantments']) for c in s['deck']),relics=len(s['native_counters']),belt=len(s['potions']))
def inspect(rec,a,identity):
    w=a['world'];s=a['seed'];k=a['arm']
    assert a['verified'] and a['model']==identity and rec['metrics']==recount(a)
    assert rec['signature']==a['signature'] and s==rec['seed'] and k==rec['arm']
    assert (rec['verification']=='FULL')==(a['status']!='ActionLimit')
    info=dict(seed=s,arm=k,status=rec['status'],actions=len(w['tape']),trace=rec['hash'],verification=rec['verification'],
        **rec['metrics'],entries=rec['entries'],calls=rec['calls'],counts=rec['counts'],decision_time=a['od_ns'],path=rec['path'])
    z={m['step']:m for m in a['model_requests']};q={m['step']:m for m in a['query']}
    acts=[];logged=[];menus=[];entries=[];cause=None
    if rec['status']=='ActionLimit':
        f=w['ov_fights'][-1]
        info['limit']=dict(step=f['step'],floor=f['floor'],enc=f['enc'],room=f['room'],path=rec['path'],sha=rec['hash'])
    if rec['status']=='Death':
        f=w['settled'][-1] if w['settled'] else None
        cause=f['room'] if f and not f['win'] else next((r['room'] for r in reversed(rec['rooms']) if r.get('dead')),'non_combat')
    for j in range(1,w['ov_end']['act']+1):
        rows=[r for r in w['rows'] if r['ov_pre']['act']==j]
        ff=[f for f,b in zip(w['settled'],w['ov_fights']) if b['entry']['act']==j]
        room=[r for r in rec['rooms'] if r['act']==j]
        state=w['ov_end'] if j==w['ov_end']['act'] else next(r['ov_pre'] for r in reversed(rows))
        now=Counter();reasons=Counter()
        for r in rows:
            t=r['step']
            if t not in z:continue
            m=z[t];choice=r['action']
            assert choice==m['choice']
            if m['kind']=='rest':
                name=r['menu'][choice]
                now['camp']+=1
                if name.startswith('RestOption'):
                    idx=int(name.split('idx: ')[1].split()[0])
                    tag=r['offers']['rest'][idx].split()[0]
                    now['camp_'+tag]+=1
                continue
            if m['kind']=='route':
                now['reroute']+=int(choice!=m['base'])
                continue
            assert m['kind']=='card'
            now['offered']+=1;reasons[m['reason']]+=1
            if m['reason']!='candidate':
                assert choice==m['base']
                continue
            assert m['model']==identity
            i=m['ids'].index(choice)
            skip=m['ids'][-1]
            now['eligible']+=1;now['changed']+=int(choice!=m['base'])
            now['skip']+=int(choice==skip);now['base_skip']+=int(m['base']==skip)
            now['take_to_skip']+=int(choice==skip!=m['base'])
            now['skip_to_take']+=int(choice!=skip==m['base'])
            p=m['picks'];f=np.array(m['future'])
            assert f.shape==(3,4,len(labels8.YF))
            y=labels8.future(a,r)
            prob=f.mean(0)[:,20 if j==1 else 19]
            later=m['ids'][int(prob.argmax())]
            gain=float(prob[:3].max()-prob[-1])
            stage=draw.segment(m['t'])
            menus.append(dict(seed=s,arm=k,act=j,stage=stage,step=t,obs=q[t]['hash'],action=choice,base=m['base'],
                F=p['F'],M=p['M'],P=p['P'],T=p['T'],future_pick=later,skip=skip,F_M=int(p['F']!=p['M']),
                M_P=int(p['M']!=p['P']),F_P=int(p['F']!=p['P']),P_T=int(p['P']!=p['T']),
                skip_future=int(later==skip),skip_P=int(p['P']==skip),tie_future=int(gain==0),
                direction=int((later==skip)==(p['P']==skip)),future_delta=gain,
                progress_gain=m['scores']['P'][-1]-min(m['scores']['P'][:-1])))
            logged.append(dict(seed=s,arm=k,act=j,stage=stage,step=t,pred=f[:,i].tolist(),label=y,skip=int(choice==skip)))
        ordinary=[f for f in ff if f['room'] in labels8.ORD]
        now.update(entry_fields(state))
        now.update(dict(battles=len(ff),ordinary=len(ordinary),ordinary_loss=sum(f['entry']-f['hp'] for f in ordinary),
           elites=sum(f['room']=='Elite' for f in ff),potions=sum(f['potions'] for f in ff),room_steps=len(room)))
        acts.append(dict(seed=s,arm=k,act=j,death=cause if j==w['ov_end']['act'] else None,stats=now,reasons=reasons))
    assert len(menus)==rec['calls'].get('card/candidate',0)
    return info,acts,menus,logged
def first_difference(s,pair,a,b,stat_a,stat_b):
    x=a['world'];y=b['world']
    j=next((n for n,(u,v) in enumerate(zip_longest(x['tape'],y['tape'])) if u!=v),None)
    if j==None:
        assert a['status']==b['status']
        return None
    u,v=[next(r for r in w['rows'] if r['step']==j) for w in (x,y)]
    assert u['ov_pre']==v['ov_pre'] and u['ov']==v['ov'] and u['ov']['kind']=='card'
    z,t=[next(m for m in c['model_requests'] if m['step']==j) for c in (a,b)]
    assert z['reason']==t['reason']=='candidate' and z['picks']==t['picks'] and z['raw']==t['raw']
    return dict(seed=s,pair=pair,step=j,act=u['ov_pre']['act'],floor=u['ov_pre']['floor'],prefix=sig(x['tape'][:j]),
        choice_A=u['action'],choice_B=v['action'],base=z['base'],skip=z['ids'][-1],A=stat_a['clear2'],B=stat_b['clear2'],
        P_margin=z['scores']['P'][-1]-min(z['scores']['P'][:-1]))
def folder(phase):return U/'extract'/phase
def process(path,phase,identity):
    dest=folder(phase)/path.name
    if dest.exists():return
    d=load(path);info=[];acts=[];menus=[];labels=[];first=[]
    for s,rr in group(d['receipts'],lambda x:x['seed']).items():
        assert len(set(r['arm'] for r in rr))==len(rr)
        if len(rr)!=4:
            assert (U/'partial-confirm'/(path.stem+'.json')).exists()
        raw={};by={}
        for rec in rr:
            p=U/rec['path'];k=rec['arm']
            assert digest(p)==rec['hash']
            a=raw[k]=load(p)
            summary,items,changes,y=inspect(rec,a,identity)
            info.append(summary);by[k]=summary;acts.extend(items);menus.extend(changes);labels.extend(y)
        for pair in PAIR:
            x,y=pair[0],pair[2]
            if x not in raw or y not in raw:continue
            item=first_difference(s,pair,raw[x],raw[y],by[x],by[y])
            if item:first.append(item)
    save(dest,dict(block=digest(path),info=info,acts=acts,menus=menus,labels=labels,first=first))
def extract(phase):
    identity=digest(U/'models'/('pilot' if phase=='takeover' else 'main')/'frozen.json')
    for path in sorted((U/'blocks'/phase).glob('*.gz')):
        process(path,phase,identity)
def aggregate(phase):
    table=defaultdict(list)
    for p in sorted((U/'blocks'/phase).glob('*.gz')):
        obj=load(folder(phase)/p.name)
        assert obj.pop('block')==digest(p)
        for k,x in obj.items():table[k].extend(x)
    return table
def menu_summary(rows):
    names=['F_M','M_P','F_P','P_T','skip_future','skip_P','direction','tie_future','future_delta','progress_gain']
    return {k:dict(n=len(v),worlds=len(set(x['seed'] for x in v)),**{a:np.mean([m[a] for m in v]) for a in names})
        for k,v in subsets(rows,dict(act=lambda x:x['act'],stage=lambda x:x['stage'],
            cell=lambda x:f"{x['act']}/{x['stage']}"))}
def future_summary(rows):
    out={}
    for k,v in subsets(rows,dict(act=lambda x:x['act'],stage=lambda x:x['stage'],skip=lambda x:x['skip'])):
        p=np.array([r['pred'] for r in v]);y=np.array([r['label'] for r in v],float);mask=np.isfinite(y)
        avg=p.mean(1)
        body=out[k]=dict(worlds=len({r['seed'] for r in v}),decisions=len(v),ensemble=metrics(y,avg,mask,True,k=='all'))
        if k=='all':
            for ix,se in enumerate(load(OUT/'protocol.json')['train']['seeds']):
                body[str(se)]=metrics(y,p[:,ix],mask,True,False)
        col=np.array([20 if r['act']==1 else 19 for r in v])
        ix=np.arange(len(v))
        ok=mask[ix,col]
        body['two_act']=error(y[ix,col],avg[ix,col],ok,True,k=='all')
        brier=(y[ix,col]-avg[ix,col])**2
        by=group(np.where(ok)[0],lambda i:v[i]['seed'])
        body['world_brier']=np.mean([brier[i].mean() for i in by.values()]) if by else None
    return out
def pool_stat(b):
    stat=Counter();reasons=Counter()
    for r in b:
        stat.update(r['stats']);reasons.update(r['reasons'])
    n=len(b)
    return dict(n=n,totals=stat,per_run={k:s/n for k,s in stat.items()},reasons=reasons,
        coverage=ratio(stat['eligible'],stat['offered']),changed=ratio(stat['changed'],stat['eligible']),
        skips=ratio(stat['skip'],stat['eligible']),mean_ordinary_net=ratio(stat['ordinary_loss'],stat['ordinary']),
        deaths=Counter(r['death'] for r in b if r['death']))
def linked(entries):
    keys=['hp','cap','pot','cards','up','relics','damage','spent','win']
    out={}
    for pair in PAIR:
        left,right=[{(z['seed'],z['act'],z['enemy']):z for z in entries if z['arm']==k} for k in (pair[0],pair[2])]
        common=[(left[i],right[i]) for i in sorted(left.keys()&right.keys())]
        result=out[pair]={}
        for k,v in subsets(common,dict(act=lambda x:x[0]['act'],enemy=lambda x:x[0]['enemy'])):
            if not v:continue
            usable=[(a,b) for a,b in v if all(x['win'] in (0,1) for x in [a,b])]
            fields={}
            for name in keys:
                rows=[(a[name],b[name]) for a,b in v if a[name]!=None and b[name]!=None]
                if rows:
                    x,y=np.mean(rows,axis=0)
                    fields[name]=[x,y,x-y]
            result[k]=dict(n=len(v),known=len(usable),rescue=sum(a['win']>b['win'] for a,b in usable),
                lost=sum(a['win']<b['win'] for a,b in usable),net=sum(a['win']-b['win'] for a,b in usable),means=fields)
    return out
def compare(phase):
    allrows=aggregate(phase)
    dest=U/'validation/behavior' if phase=='takeover' else OUT
    records=allrows['info'];rows=allrows['acts']
    both={};entrances=[];futures={};shadow={}
    for arm,subset in group(records,lambda r:r['arm']).items():
        entries=[dict(**e,seed=x['seed'],arm=arm,path=x['path']) for x in subset for e in x['entries']]
        entrances.extend(entries)
        def boss(v):
            w=sum(e['win']==1 for e in v)
            n=sum(e['win'] in (0,1) for e in v)
            return dict(reach=len(v),won=w,known=n,prob=ratio(w,n),of_runs=ratio(len(v),len(subset)))
        status={k:boss(v) for k,v in subsets(entries,dict(act=lambda x:x['act'],enemy=lambda x:x['enemy']))}
        a=[r for r in rows if r['arm']==arm]
        b=pool_stat(a)
        b['per_world']={k:v/len(subset) for k,v in b['totals'].items()}
        both[arm]=dict(n=len(subset),all_acts=b,by_act={str(j):pool_stat(v) for j,v in group(a,lambda x:x['act']).items()},boss=status,
            caps=[r['limit'] for r in subset if 'limit' in r],actions=sum(r['actions'] for r in subset),
            proofs=sum((Counter(r['counts']) for r in subset),Counter()))
        futures[arm]=future_summary([x for x in allrows['labels'] if x['arm']==arm])
        shadow[arm]=menu_summary([x for x in allrows['menus'] if x['arm']==arm])
    first={}
    for pair,items in group(allrows['first'],lambda x:x['pair']).items():
        first[pair]=dict(n=len(items),same=sum(x['A']==x['B']!='?' for x in items),act=Counter(v['act'] for v in items),
            floor=Counter(v['floor'] for v in items),median_floor=np.median([v['floor'] for v in items]))
    filecheck(dest/'behavior.json',dict(arms=both,first=first,diagnostics=shadow))
    filecheck(dest/'future.json',futures)
    filecheck(dest/'boss.json',linked(entrances))
    filecheck(dest/'first.json.gz',dict(rows=allrows['first']))
    filecheck(dest/'boss-index.json.gz',dict(rows=entrances))
    filecheck(dest/'receipts.json.gz',dict(rows=records))
    print('read',len(records),'world arms',len(entrances),'entries',len(allrows['labels']),'menus')
def main(mode,phase):
    assert phase in ('takeover','confirm')
    with mutex('behavior'):
        if mode=='follow':
            while elapsed()<33800:
                extract(phase)
                if (U/'blocks/reverse/00000.gz').exists():break
                time.sleep(25)
        elif mode=='final':
            extract(phase)
            compare(phase)
        else:raise ValueError(mode)
if __name__=='__main__':run(main)
