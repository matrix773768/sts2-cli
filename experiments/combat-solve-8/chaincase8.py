"""Recover the full continuation at a public selection, including a second pause."""
from auto8 import *
def validate(tag,label):
    preflight();bind8();p=Probe('g3');rows=[];fails=[];stats=Counter()
    try:
        with worker8(tag)as u:
            for case in read(Z/'auto8.gz'):
                for alt in [0,1]:
                    f,=p(**case['request']);a=case['card'];tape=[]
                    g=Game8(f);s=g.init;nf=None
                    try:
                        for step in range(11):
                            menu=compare8(g,s,u,f)
                            if step<3 or not alt and step<len(case['tape']):
                                assert f==case['frames'][step]
                                i=case['tape'][step]
                                code=next(k for k in menu if f['detail'][menu[k]]==f['detail'][i])
                            elif s[27]:
                                code=(max if alt else min)(menu);i=menu[code]
                            elif step>=8:break
                            else:code=0;i=menu[0]
                            tape.append([code,i,sha(raw(f))])
                            if s[290]:
                                stats[a+'.pause']+=1
                                stats['remaining'+str(sum(i>0 for i in s[291:294]))]+=1
                            nf,=p(actions=[i]);y,c,w,d=edge8(g,s,code,u,f['board']['hp'],nf)
                            tape[-1].extend([c,str(w),str(d)])
                            if y is None:break
                            f,s=nf,y
                        rows.append(dict(card=a,alt=alt,tape=tape))
                    except Exception:
                        e=traceback.format_exc();fails.append(dict(card=a,alt=alt,tape=tape,error=e[-1000:],s=list(map(str,s)),f=f,nf=nf))
                        if len(fails)<=5:print(a,step,e[-200:])
                        if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(rows),len(fails),stats)
    save('fixture/'+label+'.gz',dict(tag=tag,ok=rows,failed=fails,events=dict(stats)))
if __name__=='__main__':validate(*sys.argv[1:])
