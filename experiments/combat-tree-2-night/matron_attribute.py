"""Separate menu loss and ranking loss in exact integer units on explained public histories."""
from matron_report import *
def split(name='Leaf,Press,Rotate',mode='preview',dst='mat-diagnose'):
    d,opt,*_=roots();v=opt['win'][0]
    out=[];cases=[]
    for a in name.split(','):
        actions=get(f'{dst}/{a}/loss.gz');rows=get(f'mat-pass/{a}/receipt.json')
        full=fields(rows,'FINAL')[0][1];done=0;missing=0;how=0
        for j,n,k,m,correct,lost,qn,old,cur,*_ in fields(rows,'F'):
            g=[r for r in actions if r['turn']==j]
            amount=sum(r['loss']for r in g)
            assert amount<=old-cur and (j>4 or amount==old-cur)
            if not g:assert old==cur
            mem=defaultdict(list);miss=0;choices=0;anybest=0
            for z in g:
                assert z['loss']==z['reach']*(z['best']-z['actual'])>0
                mem[z['s']].append(z)
                b=max(z['scores'][::2]);miss+=z['reach']*(z['best']-b);anybest+=z['best']==b
                assert z['actual']==z['scores'][z['idx']*2]<=b
                choices+=len(z['ids'])
            for s,r in mem.items():
                assert all((c['ids'],c['scores'],c['idx'])==(r[0]['ids'],r[0]['scores'],r[0]['idx']) for c in r)
            top=max(mem,key=lambda s:sum(r['loss']for r in mem[s]))if g else None
            if top:
                x=mem[top][0];t=x['den']
                for i,(label,num,sc)in enumerate(zip(x['f'],x['ids'],x['scores'][::2],strict=True)):
                    cases.append(dict(arm=a,turn=j,hp=top.split()[123],enemy=top.split()[3],mass=sum(r['reach']for r in mem[top])*t/d,
                        state=sha(raw(list(map(int,top.split())))),index=i,chosen=int(i==x['idx']),path=path(num),
                        shallow=label[8]/1e9,price=label[-1]/1e9,paid=label[4],exact= sc/t,max_win=x['best']/t))
            out.append(dict(arm=a,turn=j,active=m,examined=len(g),distinct=len(mem),options=choices,had_best=anybest,weight_loss=old-cur,
                    measured=amount,missing=miss,ranking=amount-miss,omitted=old-cur-amount,fraction=amount/(old-cur)if old>cur else 1,
                    delta=(old-cur)/v,miss=miss/v,rank=(amount-miss)/v,rest=(old-cur-amount)/v))
            done+=amount;missing+=miss;how+=choices
        print(a,len(actions),how,'covered',done/(v-full),'miss %',100*missing/(v-full),
              'ranking %',100*(done-missing)/(v-full),'unknown %',100*(v-full-done)/(v-full))
    if mode=='table':
        table('MATRON-LOSS.csv',out);table('MATRON-MENUS.csv',cases)
if __name__=='__main__':split(*sys.argv[1:])
