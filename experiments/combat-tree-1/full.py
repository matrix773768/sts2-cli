"""Public state inputs, independent observer and matching convention."""
from field import *
FULL='full1'
LIMIT=20000
EXTRA=FIELDS+'work shallow finished raw issue'.split()
def exact_args(a,limit=LIMIT):
    # U denotes a uniform D2 attempt under the same incremental work cap.
    if a.startswith(('D','V','X')):return ['A' if a[0]=='D' else a[0],limit,0,3,int(a[1]),0]
    if a.startswith('F'):return ['F',limit,0,3,2,int(a[1:])]
    mode,cap=a[0],int(a[1:])
    return ['A' if mode=='U' else mode,limit,cap,3,2 if mode=='U' else 3,0]
def branch(h,r,a,shift=0,tickets=0,flags=0,current=None,limit=LIMIT):
    return send(h,'frozen' if current is None else 'branch',r,*exact_args(a,limit),flags,shift,tickets,*([] if current is None else current))
def battle_full(h,r,a,salt):
    st=stamp();v=send(h,'forest',r,*exact_args(a),0,salt,0);tm=duration(st,stamp())
    (paid,won,last),=v['B']
    assert paid==sum(d[5] for d in v['D']) and not any(d[22] for d in v['D'])
    return dict(paid=paid,won=won,last=last,steps=v['D'],salt=salt,ns=v['ns'],wall=tm['wall'],cpu=tm['cpu'])
def account(b,a):
    if a in ['G1','A1','A2','C130','R130','C55','T','E2']:return info(b,a)
    q=info(dict(b,steps=[d[:len(FIELDS)] for d in b['steps']]),a)
    v=[dict(zip(EXTRA,d,strict=True)) for d in b['steps']]
    q.update({k:sum(x[k] for x in v) for k in ['work','shallow','raw']})
    q.update(failed=sum(int(bool(d['failed'])) for d in v),budget=sum(int(d['issue']==1) for d in v),
              d0return=sum(int(d['failed']==1) for d in v),complete2=sum(d['finished']>=2 for d in v),
              capped=sum(d['issue'] in [2,3,4,5] for d in v))
    return q
def survey():
    out=[]
    with service(FULL) as h:
        for r in pilot():
            for a in ['D1','C320','D2']:
                v=branch(h,r,a)
                d=dict(zip(EXTRA,v['D'][0],strict=True))
                assert d['sampled']==0
                save(f"survey/{r['rank']}-{a}.gz",v)
                print(r['rank'],a,d['j'],round(d['total']/1e6,1),d['work'],d['shallow'],d['exact'],d['failed'],d['issue'],flush=True)
                out.append(dict(rank=r['rank'],room=r['room'],arm=a,**d))
    table('SURVEY.csv',out)
if __name__=='__main__':survey()
