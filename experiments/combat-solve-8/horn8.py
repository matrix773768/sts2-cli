"""Horn trigger witnesses at shuffle, kill and expiry. No panel outcomes."""
from auto8 import *
def play(p,u,x,name):
    f,=p(**x);g=Game8(f);s=g.init;tape=[];events=[]
    for n in range(28):
        options=compare8(g,s,u,f)
        b=f['board'];ix=action(f,name)
        def rank(a):
            tok=f['detail'][a]
            if tok.startswith('CombatResolve'):return 300
            if tok=='EndTurn':return 0
            c=b['hand'][int(re.search(r'\d+',tok).group())]['kind']
            j=re.search(r'Some\((\d+)\)',tok)
            if c==name:
                if j:return 120-b['enemies'][int(j[1])]['hp']+int(bool(b['discard']))*60
                return 130
            if j:return 100-b['enemies'][int(j[1])]['hp']
            return 85 if not b['discard']else 10
        i=max(options.values(),key=rank);a=next(t for t in options if options[t]==i)
        nf,=p(actions=[i]);y,c,w,d=edge8(g,s,a,u,b['hp'],nf)
        tape.append([sha(raw(f)),a,i,b['turn'],c,str(w),str(d),sha(raw(nf))])
        if y is None:break
        nb=nf['board']
        killed=sum(e['hp']>0 for e in b['enemies'])-sum(e['hp']>0 for e in nb['enemies'])
        if killed>0:
            tok=f['detail'][i]
            src=b['hand'][int(re.search(r'\d+',tok).group())]['kind'] if tok.startswith('PlayCard') else tok.split()[0]
            events.append([src,killed,len(b['bag']),len(b['discard']),len(nb['discard']),len(nb['hand']),nb['energy'],y[3+21]])
        f,s=nf,y
    return dict(request=x,name=name,tape=tape,events=events)
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];failed=[]
    try:
        with worker8(tag)as u:
            for enc in ('LIVING_FOG_NORMAL','FOGMOG_NORMAL','SLIMES_NORMAL','CORPSE_SLUGS_WEAK'):
                for name in ('Headbutt','SwordBoomerang','RipAndTear','Cinder'):
                    for j,sd in enumerate(risk7.domain('diagnostic')[:7]):
                        x=risk7.case(sd,enc,[name+'+',name])
                        x['control'].update(relics=['GremlinHorn'],remove=list(range(9,j+1,-1)))
                        try:ok.append(play(p,u,x,name))
                        except Exception as exc:
                            a=exc.__traceback__.tb_next.tb_frame.f_locals
                            failed.append(dict(request=x,name=name,error=traceback.format_exc()[-1200:],**{k:a[k]for k in ('f','nf','tape','events')if k in a}))
                            if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(ok),len(failed),Counter((e[0],e[2]==0)for z in ok for e in z['events']))
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
if __name__=='__main__':run(*sys.argv[1:])
