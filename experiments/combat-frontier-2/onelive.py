"""Paired native OP3 crosscheck. The planner never receives a master or graph."""
from lab import *
from review_t import coords,decode,asnum
from applications import zones,decks,key
import orjson
from contextlib import closing
from functools import lru_cache
sys.path.insert(0,str(E.parent/'combat-optimal-3'))
import delta as op
assert op.X.name=='combat-optimal-3'
groups=[(0,a)for a in (1,7,10)]+[(i,a)for i in zones for a in decks]
def decode_path(text):
    return op.word(int(''.join('%x'%'_s_b_deh_i_p_rfV'.index(t)for t in text),16))
class Actor:
    def __init__(self,i,a):
        self.p=subprocess.Popen([W/'dev1.exe','ask',str(i),str(a),'0','0','12','0','C21'],stdin=-1,stdout=-1)
        self.price=lru_cache(None)(self.ask)
    def ask(self,g,h,b,e,d):
        s=coords((g,h,b,e,d))
        self.p.stdin.write((' '.join(map(str,s))+'\n').encode());self.p.stdin.flush()
        path,fee,x,extra,value=self.p.stdout.readline().decode().split(':')
        return decode_path(path),int(fee)
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def plan(lab,i,a,n,actor):
    f=lab.start(n);frames=[f];tape=[]
    g,h,b=op.see(a,f,[op.origin(i,a,f)],op.deck(a))
    e,d=3,0
    while 'board'in f:
        p,c=actor.price(g,h,b,e,d)
        paid,ns,den,k=op.boundary(a,g,h,b,e,d,p)
        assert paid==c and k==len(p)
        for v in p:
            y=f['menu'].index(v);tape.append(y)
            f,=lab(actions=[y]);frames.append(f)
        if not ns or 'board'not in f:break
        e,d=ns[0][4:6]
        if ns[0][0]:g,h,b=op.see(a,f,[x[1]for x in ns],b)
        else:
            h=op.counts(f['board']['hand']);b=op.counts(f['board']['bag'],True)
            [g]=[x[1]for x in ns if x[2:4]==(b,h)]
    assert frames==lab(seed=n,init=True,actions=tape)
    return frames,tape
class Trace:
    def __init__(self,i,a,hp):
        tag='tdev'if i==0 else 'app'
        stem=W/f'{tag}-{i}-{a}-{hp}'
        self.y=read(stem.with_suffix('.json'))
        with gzip.open(stem.with_suffix('.gz'))as f:
            head=orjson.loads(next(f));self.data={x[0]:x for x in map(orjson.loads,f)}
        self.ids=[k for k,d in head['deck']]
        self.opens=[x[0]for x in head['opens']]
        with gzip.open(stem.with_suffix('.keys.gz'))as f:self.keys={x[0]:x for x in map(orjson.loads,f)}
    def verify(self,hist,t):
        opts=self.opens
        assert len(hist)==len(t['quotes'])
        for rank,((off,s,act,fee),q)in enumerate(zip(hist,t['quotes'])):
            [x]=[y for y in opts if y>=0 and self.keys[y][1]==coords(s)]
            rec=self.data[x]
            assert asnum(act)==self.keys[x][2] and q['path']==rec[2]
            assert act==decode(q['path'],self.ids,op) and fee==q['fee']==rec[4]
            menu=[list(u[2].to_bytes(u[3],'little'))for u in q['report']['F']if u[0]==0]
            assert menu==rec[3]and menu[q['j']]==rec[2]
            assert q['quote']==rec[8]
            opts=[y for w,y in rec[7]]
        assert set(opts)=={-1}
def check(i,a,lab):
    p=W/f'realT-{i}-{a}.gz'
    assert read(p.with_suffix('.check'))['sha']==digest(p)
    table=orjson.loads(gzip.open(p).read())
    ps=[q for q in orjson.loads(gzip.open(key(i,a)).read())if q['arm']=='P']
    info=[]
    with closing(Actor(i,a))as act:
        graphs={hp:Trace(i,a,hp)for hp in health(i,a).split(',')}
        for k,(v,p)in enumerate(zip(table,ps,strict=True)):
            s=v['master'];n=v['n'];t=v['t'];hp=v['root'].split('.')[1]
            assert s==p['master'] and n==op.seed(s,i,a) and v['root']==p['root']
            assert p['win']==1
            frames=lab(seed=n,init=True,actions=t['tape'])
            ct=collections.Counter()
            g,loss,hist=op.replay(n,frames,ct)
            assert op.rid(g)==v['root'] and loss==sum(t['paid']) and t['settled']==frames[-1]['settled']
            graphs[hp].verify(hist,t)
            frames2,tape=plan(lab,i,a,n,act)
            assert frames[0]==frames2[0]
            cc=collections.Counter()
            g2,l2,h2=op.replay(n,frames2,cc)
            assert g==g2 and ct['win']==cc['win']==1
            info.append(dict(i=i,a=a,j=k,hp=hp,master=s,paid_P=p['loss'],paid_T=loss,paid_C=l2,
                T_steps=len(t['tape']),C_steps=len(tape),segments=len(hist),Csegments=len(h2),
                Tsha=op.sha(op.raw(frames)),Csha=op.sha(op.raw(frames2)),Ctape=' '.join(map(str,tape))))
    save(W/f'single-{i}-{a}.csv',info)
    print(i,a,len(info),sum(x['segments']for x in info),flush=True)
def go():
    with closing(op.Lab())as lab:
        for i,a in groups:
            if (W/f'single-{i}-{a}.csv').exists():continue
            stem='tdev'if i==0 else 'app'
            if all((W/f'{stem}-{i}-{a}-{hp}.audit').exists()for hp in health(i,a).split(',')):
                ready()
                check(i,a,lab)
if __name__=='__main__':go()
