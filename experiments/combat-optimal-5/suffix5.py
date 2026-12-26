"""Control of the cost of a feasible suffix. Order, never drop, legal actions.
For the suffix value rank each candidate by one-turn minimum damage taken,
then by surviving enemies and resources. Verification ignores this score."""
import complete5 as old,inspect
from complete5 import *
DEST=J/'sortedfinish'
def build_sorted():
    def generate(n,modules):
        d=J/'build/up16';assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        src=(d/'math.rs').read_text('utf8')
        marker='        let target=if h==0{ZERO}else{self.floor.minimum(s,h,r)?};'
        assert src.count(marker)==1
        return src.replace(marker,marker+'''
        if n>1{
            let mut keys=[(INF,0i32,0u8);96];
            for (slot,&act) in actions[..n].iter().enumerate(){
                let m=play(&self.game,s,act);
                let q=m.state;
                let v=if h==0{self.floor.quote(m,1,r)?}else{ZERO};
                let hp=(0..2).map(|i|q.x[i]as i32).sum::<i32>();
                let live=(0..2).filter(|&i|q.x[i]>0).count()as i32;
                let resource=3*q.x[E] as i32+4*q.x[RAGE]as i32+3*q.x[STR]as i32+3*q.x[VIGOR]as i32;
                let rank=if m.state.won(){-10000}else if m.turn{10000}else{
                    hp+live*22-resource-3*(q.x[VUL]as i32+q.x[VUL+1]as i32)
                };
                keys[slot]=(v,rank,act)
            }
            keys[..n].sort_unstable();
            for i in 0..n{actions[i]=keys[i].2}
        }''')
    mathbuild.generate=generate
    mathbuild.build('us16',16)
def work(j,n):
    src=inspect.getsource(old.run).replace("'up16'","'us16'").replace("HOME/'complete5.py'","HOME/'suffix5.py'")
    src=src.replace("        d=C/k","        d=C/k\n        if d.exists():continue")
    src=src.replace("left()>3750","left()>3560").replace("left()<3750","left()<3560")
    space=vars(old).copy();space['C']=DEST
    exec(src,space)
    space['run'](j,n)
def compare():
    out=[];history=[];proof=[]
    jobs=records()['30178']
    for nm,(lo,hi,src,levels)in jobs['table'].items():
        key='30178-'+nm;l=F(lo);u=F(hi)if hi!='None'else None
        hit='original'
        for p in (A/key).glob('*/summary.json'):
            z=read(p)
            if 'exact'in z:assert F(z['lo'])==l;u=l;hit='attain'
        costs={}
        for d in [C,DEST]:
            p=d/key/'summary.json'
            costs[d.name]='';costs[d.name+'_ms']=''
            if not p.exists():continue
            z=read(p)
            costs[d.name+'_ms']=z['cpu']/1e6
            if z.get('upper'):
                assert hashfile(p.parent/'choice.txt')==z['policy'] and z['upper']==z['audit']['value']
                v=F(z['upper']);assert l<=v
                costs[d.name]=float(v)
                if u==None or v<u:u=v;hit=d.name
        out.append(dict(card=nm,choice=hit,lower=lo,upper=str(u),exact=int(l==u),**costs))
    assert len(out)==34
    (lo,x),(hi,y)=[expectation('AttackPotion',{q['card']:F(q[k])if q[k]!='None'else None for q in out})for k in ['lower','upper']]
    z=dict(k=30178,lower=str(lo),upper=str(hi),lo=float(lo),hi=float(hi)if hi!=None else '',exact=sum(v['exact']for v in out),
        fixed=sum(v['upper']!='None' for v in out),choices=[x,y])
    print(z['lo'],z['hi'],z['exact'],z['fixed'],now(),flush=True)
    sheet('SUFFIX',out);publish('SUFFIX-PROOF.json',z)
if __name__=='__main__':
    if sys.argv[1]=='build':build_sorted()
    if sys.argv[1]=='go':work(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':compare()
