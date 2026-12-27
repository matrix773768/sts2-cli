from auto8 import *
def attempt(p,u,q,variant):
    f,=p(**q);g=Game8(f);s=g.init;steps=[];seen=[]
    for j in range(17):
        b=f['board']
        menu=compare8(g,s,u,f)
        candidates=[]
        for a,i in sorted(menu.items()):
            d=f['detail'][i]
            if not d.startswith('PlayCard'):continue
            c=b['hand'][int(re.search(r'\d+',d).group())]
            if c['kind']=='Rampage':
                val=dict(c['variables']).get('RampageDamage',0);candidates.append((val,a,i))
        steps.append(dict(h=sha(raw(f)),opts=candidates,classes=[list(v)for v in g.growth],turn=b['turn']))
        if f['board']['choice']:a=next(iter(menu))
        elif candidates:
            val,a,i=(min if variant==0 else max)(candidates)
            seen.append(val)
        elif len(b['discard']) and action(f,'Headbutt')is not None:a=next(a for a,i in menu.items()if i==action(f,'Headbutt'))
        else:a=0
        i=menu[a]
        nf,=p(actions=[i]);y,bill,w,d=edge8(g,s,a,u,b['hp'],nf)
        steps[-1].update(a=a,i=i,bill=bill,w=w,d=d)
        if y is None:break
        s,f=y,nf
    return dict(inp=q,steps=steps,hits=seen)
def run(tag,label):
    bind8();preflight();p=Probe('g3');ok=[];failed=[]
    try:
        with worker8(tag)as u:
            for deck in (['Rampage']*2,['Rampage']*3,['Rampage','Rampage+'],['Rampage']*2+['Headbutt']):
                for i,sd in enumerate(risk7.domain('diagnostic')[:10]):
                    q=risk7.case(sd,'MAWLER_NORMAL',deck)
                    q['control']['remove']=[9,8,4,3,2,1]
                    try:ok.append(attempt(p,u,q,i%2))
                    except Exception as e:
                        v=e.__traceback__.tb_next.tb_frame.f_locals
                        failed.append(dict(inp=q,trace=traceback.format_exc()[-1500:],**{k:v[k]for k in ('steps','f','nf')if k in v}))
                        if len(failed)<4:print(failed[-1]['trace'][-260:])
                        if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
    tt=[t for r in ok for t in r['steps']]
    print(len(ok),len(failed),len(tt),'split hands',sum(len(set(v for v,a,i in t['opts']))>1 for t in tt),'bonus',Counter(h for t in ok for h in t['hits']))
if __name__=='__main__':run(*sys.argv[1:])
