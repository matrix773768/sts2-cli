from grants8 import *
def attempt(p,u,v,x,card):
    f,=p(**x)
    if not risk7.playcard(f,card):return
    g=Game8(f);s=g.init;events=[]
    def act(a):
        nonlocal f,s
        i=compare8(g,s,u,f)[a];nf,=p(actions=[i])
        y,c,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
        events.append([sha(raw(f)),i,a,c,w,d,sha(raw(nf))])
        if y is not None:compare8(g,y,u,nf)
        s,f=y,nf
    act(82)
    assert f['board']['choice']['options'][v['pick']][0]==v['name']
    act(98+v['pick'])
    menu=compare8(g,s,u,f);a=next((a for a,i in menu.items()if i in risk7.playcard(f,card)and a<65),None)
    if not a:return
    before=list(f['board']['hand']);n=len(before)-1
    if s[41]:
        _,_,_,d,rows=u.step(g,s,a)
        j=s[41]-1
        if n:
            assert d==n and sum(w for w,z in rows if not z[41])==1,(d,n,[(w,z[41]) for w,z in rows])
            paid=(s[0]>>(8*j)&255)-1-int((a-1)//4==j)
            assert sum(w for w,z in rows if z[41]and (z[0]>>(8*j)&255)==paid)==paid
    act(a)
    if not s:return
    name=v['name'];gone=int(not s[41]);wait=bool(s[340])
    if name=='HowlFromBeyond':assert wait==bool(gone)
    for step in range(3):
        if not s:break
        act(0)
        if s:assert not s[340]
    return dict(request=x,name=name,source=card,events=events,n=n,paid=paid,gone=gone,auto=wait)
def run_cases(tag,label):
    bind8();preflight();p=Probe('g3');bad=[];ok=[]
    try:
        with worker8(tag)as u:
            for v in read(L/'combat-solve-6/run01/lead.gz')['arms']:
                if v['source']!='potion'or v['name']not in ['HowlFromBeyond','Anger','PerfectedStrike','Cinder']:continue
                for card in ['Cinder','TrueGrit']:
                    for i in range(11):
                        x=copy.deepcopy(v['inp']);c=x['control'];name=v['name']
                        c.update(enc='MAWLER_NORMAL',remove=[9,8,7,6,5,4,3,2,1,0][:i],add=[[card,0]]*2+([]if name=='HowlFromBeyond' else [[name,0]]*2))
                        try:
                            q=attempt(p,u,v,x,card)
                            if q:ok.append(q)
                        except Exception as e:
                            cur=e.__traceback__;bag={}
                            while cur:
                                if cur.tb_frame.f_code.co_name in ('attempt','act'):bag.update(cur.tb_frame.f_locals)
                                cur=cur.tb_next
                            bad.append(dict(request=x,error=traceback.format_exc()[-1600:],**{k:bag[k]for k in ('events','f','nf','before')if k in bag}))
                            if len(bad)<=3:print(card,name,i,bad[-1]['error'][-280:])
                            if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(ok),len(bad),sum(t['auto']for t in ok),sum(t['paid']>0 for t in ok),Counter((v['source'],v['gone'])for v in ok))
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=bad))
if __name__=='__main__':run_cases(*sys.argv[1:])
