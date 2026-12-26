"""Replay certified offline contingencies on the unaltered native development
start. This is a witness test only and is never used as a strategy result."""
from attainreal5 import *
import compare5,line5,floor5
def check(k):
    h,t,_=DESIGN[k]
    d=A/str(k)/f'{h}-{t}'
    x=read(d/'summary.json');b=read(A/str(k)/'confirm.json')
    assert b['value']['value']==x['lo']and hashfile(d/'choice.txt')==x['policy']
    f=real(k);g=Game(f)
    moves={}
    with (d/'choice.txt').open()as inp:
        for line in inp:
            a=tuple(map(int,line.split()))
            assert a[:-1]not in moves and len(a)==len(g.init)+3
            moves[a[:-1]]=a[-1]
    assert len(moves)==x['exact']['states']
    def run():
        p=Probe('g3');m=Machine('m40b')
        reserve=g.units(t)[0];remain=t;r=reserve
        def select(z,s,m,v,i):
            nonlocal remain,r
            assert z.code==g.code and g.init==z.init
            a=moves[(*s,remain,r)]
            assert a in v
            cost,draw,end,den,options=m.step(g,s,a)
            if end:remain-=1;r=reserve
            elif draw:r-=1
            assert remain>=0 and r>=0
            return a,None
        try:return compare5.play(p,m,prefix(k),select)
        finally:p.close();m.close()
    a=run();r=run()
    assert a==r
    store(d/'native.gz',dict(run=a,again=r,at=now(),src=hashfile(HOME/'attaincheck5.py')))
    print(k,len(moves),len(a['tape']),a['loss'],a['dead'],now(),flush=True)
def lower(k):
    h,t,_=DESIGN[k];d=A/str(k)/f'{h}-{t}'
    x=read(d/'summary.json')
    old=read(J/x['lower'])
    assert x['root']==old['public']==sha(raw(real(k)))
    z=floor5.evaluate(real(k),h,0,2250000,min(203000000,int(old['low']['visits']*1.8)+1000000),'m40b')
    if 'value'in z:assert z['value']==x['lo']
    store(d/'recheck.json',z)
    print(k,z.get('value'),z.get('stop'),z['wall']/1e9,now(),flush=True)
if __name__=='__main__':
    for k in map(int,sys.argv[2:]):(check if sys.argv[1]=='native'else lower)(k)
