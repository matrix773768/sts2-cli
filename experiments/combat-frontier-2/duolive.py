"""Primary physics crosscheck, public binding and paired prices on OP4 lab worlds.
Run separately from T and OP3 observers (the versioned readers import 'dp')."""
from lab import *
from contextlib import closing
from functools import lru_cache
import orjson
sys.path.insert(0,str(E.parent/'combat-optimal-4'))
import delta as op
assert op.X.name=='combat-optimal-4'
grid4=[(i,a)for i in (7,8) for a in [0,1,2,4,7,10,22]]
modes4=['D21','M21','D00','D11','D20']
def vector(z,s):
    g,h,b,e,d=s
    return (z,*g[1:5],g[10],*g[8:10],*h,*b,e,d)
def word4(seq):
    return sum(op.ACT.index(x)*16**k for k,x in enumerate(reversed(seq)))
def decode4(a,seq):
    ids=[k for k,n in enumerate(op.deck(a))if n]
    def decode(v):
        if not v:return 'E'
        k=ids[(v-1)//4];t=(v-1)%4
        assert t==0 or t==1 and k in (0,2,4,5,6)
        return op.LET[k]+(str(t)if k in (0,2,4,5,6)else '')
    return tuple(decode(x)for x in seq)
def menu4(a,q):
    return [decode4(a,x[2].to_bytes(x[3],'little'))for x in q['report']['F']if x[0]==0]
class Script:
    def __init__(self,i,a,modes=modes4):
        self.exe=W/'duo2.exe'
        assert read(D/'LOCK-DUAL.json')['sha256'][self.exe.name.join(['combat-frontier-2/',''])]==digest(self.exe)
        self.p=subprocess.Popen([self.exe,'ask',str(i),str(a),'1.1','0','13','0',','.join(modes)],stdin=-1,stdout=-1)
        self.modes=modes
        self.costs=lru_cache(None)(self.call)
    def call(self,key):
        self.p.stdin.write((' '.join(map(str,key))+'\n').encode());self.p.stdin.flush()
        bits=self.p.stdout.readline().split()
        assert len(bits)==3*len(self.modes)
        return {m:(op.word(v.decode()),int(p),float(q))for m,v,p,q in zip(self.modes,bits[0::3],bits[1::3],bits[2::3])}
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def physical(lab,i,a,n,actor,mode):
    f=lab.start(n);frames=[f]
    starts=[op.origin(i,a,f)]
    z=0
    g,h,b=op.see(a,f,starts,op.deck(a))
    e,d=3,0
    while 'board'in f:
        s=(g,h,b,e,d)
        p,now,quote=actor.costs(vector(z,s))[mode]
        fee,ns,den,length=op.boundary(a,*s,p)
        assert length==len(p) and fee==now
        for code in p:
            m=f['menu'].index(code)
            f,=lab(actions=[m]);frames.append(f)
        if not ns or 'board'not in f:break
        e,d=ns[0][4:6]
        if ns[0][0]:
            z+=1
            g,h,b=op.see(a,f,[x[1]for x in ns],b)
        else:
            hand=f['board'];h=op.counts(hand['hand']);b=op.counts(hand['bag'],True)
            [g]=[x[1]for x in ns if x[2:4]==(b,h)]
        assert z<40
    return frames
def readworld(t):
    k=W/f'realT-{t[0]}-{t[1]}.gz'
    m=read(k.with_suffix('.check'));assert m['sha']==digest(k)
    return orjson.loads(gzip.open(k).read())
def pair(i,a):
    ready()
    output=W/f'duoreal-{i}-{a}.gz'
    if output.exists():
        assert read(output.with_suffix('.check'))['sha']==digest(output)
        return
    j=7 if i==7 else 19
    data=readworld((i,a))
    paid=[];events=[]
    with closing(Script(i,a))as actor,closing(op.Lab())as lab:
        for v in data:
            ready(False)
            n=v['n'];s=v['master']
            p=op.read(op.K/f'paired/{op.cell(j,a)}-{s}.gz')['P'];t=v['t']
            assert n==p['n']==op.seed(s,j,a)
            assert 'error'not in t and 'pass_to_native'not in t
            framehash=None
            record=[]
            for mode in ('P','T','D21','M21'):
                if mode in ('P','T'):
                    tape=p['w']['tape']if mode=='P'else t['tape']
                    frames=lab(seed=n,init=True,actions=tape)
                else:
                    frames=physical(lab,j,a,n,actor,mode)
                    tape=[x['index']for x in frames[1:]]
                    assert frames==lab(seed=n,init=True,actions=tape)
                first=op.sha(op.raw(frames[0]))
                if framehash is None:framehash=first
                else:assert first==framehash
                ctr=collections.Counter()
                g,loss,hist=op.replay(n,frames,ctr)
                assert op.rid(g)==v['root'] and ctr['win']+ctr['death']==1
                win=ctr['win'];hp=frames[-1]['settled']if win else 0
                if mode=='P':
                    assert op.sha(op.raw(frames))==p['digest']and loss==p['loss']
                if mode=='T':
                    assert (hp,win)==(t['settled'],int(not t['death'])) and len(t['quotes'])==len(hist)
                logs=[];z=0
                for k,(off,st,act,amount)in enumerate(hist):
                    raw=vector(z,st)
                    opts=actor.costs(raw)
                    for m,(path,c,_)in opts.items():
                        paid0,_,_,count=op.boundary(a,*st,path)
                        assert len(path)==count and c==paid0
                    if mode in modes4:assert opts[mode][0]==act
                    menu=[]
                    if mode=='T':
                        q=t['quotes'][k]
                        menu=menu4(a,q)
                        assert menu[q['j']]==act==decode4(a,q['path']) and q['fee']==amount
                        for u in menu:assert op.boundary(a,*st,u)[-1]==len(u)
                    logs.append((off,z,st,word4(act),amount,list(map(word4,menu)),[word4(opts[m][0])for m in modes4]))
                    z+=act[-1]=='E'
                record.append(dict(m=mode,win=win,hp=hp,loss=loss,tape=tape,hash=op.sha(op.raw(frames)),log=logs))
            events.append(dict(seed=n,master=s,root=v['root'],rows=record,first=framehash))
        print(i,a,len(data),actor.costs.cache_info(),flush=True)
    with gzip.open(output,'xb',compresslevel=2)as f:f.write(orjson.dumps(events))
    dump(output.with_suffix('.check'),dict(sha=digest(output),n=len(events),when=now()))
def queue():
    for i,a in grid4:
        p=W/f'duoreal-{i}-{a}.check'
        if not p.exists():
            ready()
            rc=subprocess.run([sys.executable,'-B',__file__,str(i),str(a)])
            if rc.returncode:print('failed',i,a,rc.returncode,flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:pair(*map(int,sys.argv[1:]))
    else:queue()
