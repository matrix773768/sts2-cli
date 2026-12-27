"""Forced tests of status duplication and relative activation order."""
from auto8 import *
def case(p,u,q,kind,i):
    f,=p(**q);g=Game8(f);s=g.init;trace=[];hit=0
    for step in range(35):
        m=compare8(g,s,u,f);b=f['board']
        item=next((j for j,d in enumerate(f['detail'])if d.startswith('DrinkPotion')),None)
        if kind=='status':
            j=action(f,'Slimed')
            if j is not None and item is not None:j=item
            elif j is None:j=m[0]
        else:
            j=m[0]
            if item is not None:j=item
            elif not trace or len(trace)<4:
                order=[i%len(b['enemies'])]
                opts=[]
                for z,d in enumerate(f['detail']):
                    if d.startswith('PlayCard')and d.endswith('Some('+str(order[0])+') }'):
                        if b['enemies'][order[0]]['hp']>(6+3*(i//4%2)):opts.append(z)
                if opts:j=opts[0]
        a=next(k for k,v in m.items()if v==j)
        event=f['detail'][j]
        name=b['hand'][int(re.search(r'\d+',event).group())]['kind']if event.startswith('PlayCard')else event.split()[0]
        nf,=p(actions=[j])
        y,c,w,d=edge8(g,s,a,u,b['hp'],nf)
        trace.append([a,j,name,s[47],c,str(w),str(d),sha(raw(nf))])
        if name=='Slimed'and trace[-2][2]=='DrinkPotion':hit+=1
        if y is None:break
        s,f=y,nf
    return dict(q=q,tape=trace,hit=hit,kind=kind)
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];failed=[]
    try:
        with worker8(tag)as u:
            for room in ('CORPSE_SLUGS_NORMAL','CORPSE_SLUGS_WEAK','SLIMES_NORMAL'):
                for i,sd in enumerate(risk7.domain('diagnostic')[:50]):
                    kind='status'if room=='SLIMES_NORMAL'else 'slug'
                    q=risk7.case(sd,room,[])
                    if kind=='slug':
                        q['control'].update(relics=['BronzeScales'],potions=['LiquidBronze']if i%4 else [])
                    else:q['control'].update(potions=['Duplicator'])
                    try:ok.append(case(p,u,q,kind,i))
                    except Exception as exc:
                        local=exc.__traceback__.tb_next.tb_frame.f_locals
                        failed.append(dict(q=q,error=traceback.format_exc()[-1500:],**{k:local[k]for k in ('f','nf','trace','name')if k in local}))
                        if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(ok),len(failed),Counter(x[3]for t in ok for x in t['tape']),sum(v['hit']for v in ok))
    for x in failed[:2]:print(str(x.get('name')),x['error'][-180:])
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
if __name__=='__main__':run(*sys.argv[1:])
