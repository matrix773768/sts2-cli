"""One live application, then separately extract a positive-probability mathematical witness."""
import transfer2
import late,coldframe,match8
from islands import *
import matron2
from fractions import Fraction
def decode_actions(n):
    z=[]
    while n:z.append((n&255)-1);n>>=8
    assert z
    return z
@contextmanager
def actor(tag):
    exe=OUT/tag/'proof.exe'
    assert pin(exe)==get(tag+'/proof.json')['exe']
    with subprocess.Popen([exe,'22','ask'],cwd=exe.parent,stdin=-1,stdout=-1)as p:
        def line():
            x=p.stdout.readline()
            assert x,'solver exited'
            return x.decode().strip().split()
        def send(*args):
            p.stdin.write((' '.join(map(str,args))+'\n').encode());p.stdin.flush()
        def ask(turn,s):
            send(turn,*s)
            r=line()
            while r[0]=='ROOT':r=line()
            assert r[0]=='ANSWER'
            word,num,life,d=map(int,r[1:])
            assert 0<=num<=d and 0<=life<=num*s[123]
            return dict(path=decode_actions(word),num=num,life=life,total=d)
        try:
            p.stdin.write(matron2.root());p.stdin.flush()
            while line()[0]!='READY':pass
            yield ask
            p.stdin.close()
            assert line()[0]=='V'
            assert p.wait()==0
        finally:
            if p.poll()is None:p.kill()
def live_path(tag,dst,w,ask):
    k='59_7';r=fresh(AREA)[k]
    t=coldframe.receipt(r,None)
    with closing(Life())as pr,observe('v55c')as u:
        f=match8.open_live(pr,t);g=late.admit(f);s=g.init
        assert {k:f[k]for k in r['frame']}==r['frame']
        assert json.loads(raw(dict(code=g.code,state=s)))==get('south/59_7-Press.gz')['initial']
        initial=f;fees=0;trace=[];turns=[]
        for i in range(1,13):
            assert i==f['board']['turn']
            q=ask(i,s);turns.append(dict(start=len(trace),**q))
            print(i,'actual',s[123],s[3],q['path'],q['num']/q['total'])
            for j,a in enumerate(q['path']):
                menu=w.compare8(g,s,u,f)
                nf,=pr(actions=[menu[a]])
                z,c,n,d=w.edge8(g,s,a,u,s[123],nf)
                fees+=c
                trace.append(dict(a=a,cmd=menu[a],text=f['detail'][menu[a]],s=s,frame=nf,c=c,n=n,d=d))
                f,s=nf,z
                if s is None:
                    assert j+1==len(q['path'])
                    save(dst+'/native.gz',dict(tag=tag,trace=trace,turns=turns,paid=fees,initial=initial))
                    print('native',len(trace),fees,nf['settled'])
                    return
                assert n==d or j+1==len(q['path'])
    raise RuntimeError('unexpected length')
def witness(tag,dst,w,ask):
    # Off-policy display only. It is impossible to request a specific
    # physical draw from either live actor.
    v=get(dst+'/native.gz');g=late.admit(v['initial']);s=g.init
    example=[];mass=Fraction(1)
    with observe('v55c')as u:
        for i in range(1,13):
            q=ask(i,s)
            assert q['num']>0
            p=dict(s=s,**q);example.append(p)
            for j,a in enumerate(q['path']):
                assert a in u.menu(g,s)
                fee,n,tm,d,rows=u.step(g,s,a)
                assert sum(y for y,z in rows)==d
                if not tm:
                    assert d==1 and len(rows)==1 and not fee
                    s=rows[0][1]
                    if not s[3]:
                        assert j+1==len(q['path']) and s[123]
                        assert q['num']==q['total']and q['life']==s[123]*q['num']
                        p.update(ended=True,fee=fee,num_draw=1,den_draw=1)
                        save(dst+'/witness.gz',dict(example=example,mass=str(mass),hp=s[123]))
                        print('witness',i,s[123],str(mass))
                        return
                    continue
                assert j+1==len(q['path']) and n==5
                options=[]
                for m,z in rows:
                    sub=ask(i+1,z);assert sub['total']*d==q['total']
                    options.append((m*sub['num'],m*sub['life'],m,z))
                assert sum(r[0]for r in options)==q['num'] and sum(r[1]for r in options)==q['life']
                _,_,m,s=max(options);mass*=Fraction(m,d)
                p.update(ended=False,fee=fee,num_draw=m,den_draw=d)
    raise RuntimeError('no terminal')
def run(tag='ml5',dst='mat-check'):
    w=late.setup_late()
    keep(dst+'/plan.json',dict(tag=tag,code=pin(HOME/'matron_path.py'),proof=pin(OUT/tag/'proof.exe')))
    with actor(tag)as ask:
        if not (OUT/dst/'native.gz').exists():live_path(tag,dst,w,ask)
        if not (OUT/dst/'witness.gz').exists():witness(tag,dst,w,ask)
def check(dst='mat-check'):
    w=late.setup_late();k='59_7';r=fresh(AREA)[k];req=coldframe.receipt(r,None)
    row=get(dst+'/native.gz');tape=[v['cmd']for v in row['trace']];out=[]
    with closing(Life())as pr,closing(gates8.Probe('g3'))as obs,observe('v55c')as u:
        actual=pr(**req,actions=tape,history=True);coldframe.prior(actual[0])
        assert actual==[row['initial']]+[v['frame']for v in row['trace']]
        independent=obs(**req,actions=tape)
        assert all(x=={a:y[a]for a in x}for x,y in zip(independent,actual,strict=True))
        g=late.admit(actual[0]);s=g.init;total=0;fees=0
        for turn,q in enumerate(row['turns'],1):
            assert q['start']==total
            out.append(display('native',turn,s,q))
            for a in q['path']:
                rec=row['trace'][total];step=actual[total];total+=1
                assert list(s)==rec['s']and step['detail'][rec['cmd']]==rec['text']and rec['a']==a
                m=w.compare8(g,s,u,step)
                assert m[a]==rec['cmd'] and coldframe.payment(independent[total]['paid'])==rec['c']
                cost,_,_,den,x=u.step(g,s,a)
                fees+=rec['c']
                last=total==len(tape)
                assert cost==rec['c']+128*int(last and not actual[-1]['settled'])
                if last:s=None
                else:s=tuple(row['trace'][total]['s'])
                n=sum(n for n,t in x if t==s or last and (not t[123]or not t[3]))
                assert n>0 and n*rec['d']==den*rec['n']
        assert fees==row['paid']and total==len(tape)
    v=get(dst+'/witness.gz');s=g.init;mass=Fraction(1)
    with external('v55c')as io:
        for i,q in enumerate(v['example']):
            assert list(s)==q['s'];out.append(display('witness',i+1,s,q))
            d,c,_,_,_=io(*g.code,*s,*q['path'])
            assert c==q['fee'] and d==q['den_draw']
            if q['ended']:
                m,won,*z=io('ticket',0);assert won and z[123]==v['hp']and d==1
            else:
                s=tuple(v['example'][i+1]['s']);m,=io('member',*s)
                assert m==q['num_draw'];mass*=Fraction(m,d)
    assert str(mass)==v['mass']
    table('MATRON-PLAY.csv',out)
    print('checked',len(tape),fees,v['hp'],str(mass))
def display(path,i,s,q):
    return dict(origin=path,turn=i,hp=s[123],enemy=s[3],block=s[6],phase=s[15],vulnerable=s[9],fork=s[176],ramp=s[28],
              hand=' '.join(str(j)for j in range(9)for _ in range((s[0]>>(8*j))&255)),
              path=' '.join(map(str,q['path'])),win=str(Fraction(q['num'],q['total'])),prob=q['num']/q['total'],
              draw_num=q.get('num_draw',''),draw_den=q.get('den_draw',''))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
