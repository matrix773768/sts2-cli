"""Conditional post hoc valuation of the 2-by-2 destination intervention.
Reuse already measured slot/condition pairs. Buy only genuinely missing ones."""
from sumss import *
from fixedss import query,sample,conf
from strongss import lanes,Client,check,closing,guard
import csv
NAMES=['baseline','physical','proxy','both']
def survey():
    records=list(csv.DictReader((DOC/'DEST_DETAIL.csv').read_text('utf8').splitlines()))
    assert len(records)==519
    return {x['key']:[int(x[t+'_end'])for t in NAMES]for x in records}
def schedule():
    before=get('cont/hc/plan.json')
    plans={q['r']['key']:q for q in before['rows']}
    assert before['domain']==31
    assert all(read(f)['domain']!=71 for f in (OUT/'cont').glob('*/plan.json'))
    needed=[];data=survey();group=Counter()
    for i,r in enumerate(sample('held')):
        k=r['key'];slots=data[k]
        if len(set(slots))==1:continue
        x=get('fixed/hf/'+k+'.gz')
        assert x['r']==r
        scheme=plans.get(k)
        if scheme:
            assert r==scheme['r'] and scheme['menu']==menu(x)
            used=scheme['ids'];base=scheme['base']
        else:
            used=[];base=(0xdf<<56)+(71<<44)+(i<<28)
        extra=[j for j in unique(slots)if j not in used]
        group.update(roots=1,uncovered_roots=int(bool(extra)),slots=len(extra),new=int(not used))
        needed.append(dict(key=k,r=r,menu=menu(x),base=base,ids=extra,matched=used,slots=slots))
    a=dict(counts=group,source=digest(OUT/'cont/hc/plan.json'),table=digest(DOC/'DEST_DETAIL.csv'),rows=needed,
           method='First common prefix of 48, tranches of three, stop on clock alone',domain=71)
    info(group,save('cont/dx/plan.json',a))
def ticket(k,i):return f'cont/dx/full/{k}-{i:02}.gz'
def worker(stop,lane,total):
    check()
    plan=get('cont/dx/plan.json')
    with conf(),closing(Client('judge1'))as host:
        for t in range(int(lane),48,int(total)):
            for e in plan['rows']:
                if not e['ids']:continue
                k=e['key'];r=e['r']
                if (OUT/ticket(k,t)).exists():continue
                if remaining()<=int(stop):
                    info('clock',lane,t,k,remaining())
                    return
                guard()
                x=host.wide(query(r),cont_ss=e['ids'],serial_ss=e['base']+(t<<12),step_d=r['idx'],roll_ss=False,n_ss=1)
                assert x['menu']==e['menu'] and x['ids']==e['ids']and len(x['runs'])==1
                assert all(q[0]is not None and q[4]<4096 for q in x['runs'][0])
                save(ticket(k,t),orjson.dumps(x))
            if t<3 or t%9==0:info('column',lane,t+1,remaining())
def review():
    plan=get('cont/dx/plan.json')
    assert plan['source']==digest(OUT/'cont/hc/plan.json') and plan['table']==digest(DOC/'DEST_DETAIL.csv')
    data=survey()
    known={e['r']['key']:e for e in get('cont/hc/plan.json')['rows']}
    buying=[e for e in plan['rows']if e['ids']]
    n=0
    for i in range(48):
        if any(not (OUT/ticket(e['key'],i)).is_file()for e in buying):break
        n+=1
    n=n//3*3
    assert n>=3
    info('complete',n,plan['counts'])
    bykey={e['key']:e for e in plan['rows']}
    book={};fresh=0
    for i,r in enumerate(sample('held')):
        k=r['key']
        if len(set(data[k]))==1:
            assert k not in bykey
            book[k]=dict(donor=r['donor'],slot=data[k],hp=[[0]*n]*4)
            continue
        e=bykey[k];assert e['r']==r and e['slots']==data[k]
        slots={}
        if k in known:
            old=known[k]
            assert e['base']==old['base'] and e['matched']==old['ids'] and e['menu']==old['menu']
            cells=[]
            for f in sorted((OUT/'cont/hc/full').glob(k+'-*.gz')):
                z=read(f)['record']
                assert z['start']==e['base']+(len(cells)<<12)and z['ids']==e['matched']
                cells.extend(z['runs'])
            assert len(cells)==48
            for h,j in enumerate(e['matched']):slots[j]=[x[h][0] for x in cells[:n]]
        else:assert not e['matched']and e['base']==(0xdf<<56)+(71<<44)+(i<<28)
        if e['ids']:
            assert not set(e['ids']).intersection(slots)
            for j in e['ids']:slots[j]=[]
            for t in range(n):
                x=get(ticket(k,t))
                assert x['start']==e['base']+(t<<12)and not x['roll']and x['menu']==e['menu']and x['ids']==e['ids']
                for j,row in zip(e['ids'],x['runs'][0],strict=True):
                    assert row[0]is not None and 0<=row[4]<4096
                    slots[j].append(row[0]);fresh+=1
        book[k]=dict(donor=r['donor'],slot=data[k],hp=[slots[j]for j in data[k]])
    assert len(book)==519 and fresh==n*plan['counts']['slots']
    report=[];detail=[]
    for a,b in ((0,1),(0,2),(0,3),(1,3),(2,3)):
        out=[]
        for k,z in book.items():
            left,right=z['hp'][a],z['hp'][b]
            h=sum(right)-sum(left)
            pos=sum(x==0<y for x,y in zip(left,right,strict=True))
            neg=sum(y==0<x for x,y in zip(left,right,strict=True))
            du=(h+48*(pos-neg))/n
            assert abs(du-mean(u(y)-u(x)for x,y in zip(left,right)))<1e-8
            out.append(dict(donor=z['donor'],changed=int(z['slot'][a]!=z['slot'][b]),du=du,hp=h/n,rescue=pos,lost=neg))
            if out[-1]['changed']:detail.append(dict(key=k,old=NAMES[a],new=NAMES[b],n=n,**out[-1]))
        row=dict(old=NAMES[a],new=NAMES[b],roots=len(out),n=n,changed=sum(q['changed']for q in out),
                 rescue=sum(q['rescue']for q in out),lost=sum(q['lost']for q in out),
                 **interval(out,'du'),**interval(out,'hp'))
        report.append(row);print(row)
    if n==48:
        ref=report[2]
        assert ref['changed']==120 and ref['rescue']==52 and ref['lost']==102 and abs(ref['du']+.1705)<.0001
    output('DEST_STRONG',report)
    output('DEST_CHANGED',detail)
    checks=0;redo=[]
    with conf(),closing(Client('judge1'))as host:
        for e in buying[:2]:
            r=e['r'];k=e['key'];t=n-1
            y=host.wide(query(r),cont_ss=e['ids'],serial_ss=e['base']+(t<<12),step_d=r['idx'],roll_ss=False,n_ss=1,
                        diff_ss=True,audit_salt=43108)
            for old,new in zip(get(ticket(k,t))['runs'][0],y['runs'][0],strict=True):
                assert old[:7]==new[:7]
                checks+=new[2]
            redo.append(y)
    evidence=dict(n=n,fresh=fresh,checked=checks,repeats=redo,plan=digest(OUT/'cont/dx/plan.json'))
    info('receipt',n,fresh,checks,save('verify/dx.gz',orjson.dumps(evidence)))
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='plan':schedule()
    elif op=='run':lanes(3,'lane',args[0])
    elif op=='lane':worker(*args)
    elif op=='score':review()
    else:raise ValueError(op)
