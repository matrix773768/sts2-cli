from habitat4 import *
from itertools import product
def suite():
    rows=[]
    for split,stocks,lives,pressures in [
        ('setup',[(6,4,0),(5,4,1)],[39,48,60,69],[(0,20),(10,10),(20,0)]),
        ('transfer',[(4,7,0),(7,4,0),(4,6,1),(7,3,1)],[35,43,46,51,57,61],[(1,22),(8,15),(15,8),(22,1),(19,19)])]:
        for (s,d,k),hp,(x,y) in product(stocks,lives,pressures):
            for opening in ['BHSSS','BHSSD']:
                rows.append(dict(j=len(rows),part=split,s=s,d=d,k=k,hp=hp,x=x,y=y,opening=opening))
    return rows
def roots(s):
    def move(seq,hand,left,pinned):
        yield seq,pinned
        for name in sorted(set(hand)):
            price=1+(name=='B')
            if price>left:continue
            for pin in (sorted(set(seq))if name=='H'and seq else [pinned]):
                yield from move(seq+name,hand.replace(name,'',1),left-price,pin)
    result={}
    for seq,pin in move('',s,3,''):
        damage=0;debuff=False
        for k in seq:
            raw=dict(B=8,H=9,S=6,D=0)[k]
            damage+=raw*3//2 if debuff else raw
            debuff|=k=='B'
        result[(damage,5*seq.count('D'),int(debuff),'SDKB'.find(pin)if pin else -1)]=seq+'~'+pin
    return result
def request(c,r):
    hit,block,v,pin=r
    return (c['s'],c['d'],c['k'],pin,max(0,c['hp']-hit),v,c['x'],c['y'])
def rust():
    root=HOST/'math';root.mkdir(exist_ok=True)
    p=(HOST/'build/oak/project.rs').read_text('utf8')
    text=(p[p.index('#[derive(Clone,Copy,Default,Eq'):p.index('fn unit(')]+
          p[p.index('#[derive(Clone,Copy,Default,Debug,Eq'):p.index('#[derive(Clone,Copy,Default,Debug)]\npub struct Task')]+
          p[p.index('fn remaining('):p.index('#[derive(Clone,Debug,Default)]\npub struct Forecast')])
    code=root/'study.rs'
    code.write_bytes(('mod window;\n'+text+(X/'puzzle.rs').read_text('utf8')).encode())
    shutil.copyfile(X/'window.rs',root/'window.rs')
    bin=Path(get(HOST/'build/oak/input.json')['args'][0]).parent
    cc=next(bin.parent.rglob('*gcc.exe'))
    exe=root/'study.exe'
    subprocess.run([bin/'rustc.exe','--edition=2021','-O','-C','linker='+str(cc),code,'-o',exe],env=dict(os.environ,PATH=str(bin)+os.pathsep+os.environ['PATH']),check=True,cwd=root)
    return exe
def freeze():
    src=HOST/'build/oak'
    plan=dict(suite=suite(),cost='unlimited paid before healing. First threat 8. Two scheduled hits x y, then certain kill. D=5 S=6 H=9 B=8+2 K=30. Distinct tagged deals without replacement. 3 energy. K and B cost 2. Full root vs fixed BH/HSS. Uniform physical hands. Transfer withheld from harness tests.',
        main='forecast only deletion of second-window vulnerability increment. Same implemented actions. Frozen native dev33 and all 47 opener comparison. Qualitative non-transfer if action unchanged. Compare target and alternative paths with new worlds.',cfg=get(HOST/'build/oak/pin.json'))
    lock('WINDOW',plan,[src/'input.json',src/'project.rs',src/'planner.exe'])
def solve():
    spec=get(D/'WINDOW.json')['plan'];assert spec['suite']==suite()
    work=[(c,r,w)for c in suite()for r,w in roots(c['opening']).items()]
    reqs=sorted({request(c,r)for c,r,_ in work})
    output=subprocess.check_output([HOST/'math/study.exe'],input=''.join(' '.join(map(str,t))+'\n'for t in reqs).encode())
    answers=dict(zip(reqs,map(json.loads,output.splitlines()),strict=True))
    rows=[]
    for c,r,w in work:
        hit,block,v,pin=r;key=request(c,r);a=answers[key]
        first=max(8-block,0)if hit<c['hp']else 0
        rows.append(dict(**c,word=w,hit=hit,guard=block,v=v,pin=pin,first=first,
            full=a[0]+first,real=a[1]+first,fade=a[2]+first,fade_real=a[3]+first,
            rough=a[4]+first,rough_real=a[5]+first,cold=a[6]+first,fail=a[8],stock=a[9]))
    record(W/'solutions.gz',rows)
    print(len(reqs),len(rows),len(suite()))
if __name__=='__main__':
    if sys.argv[1]=='compile':
        h=rust();print(subprocess.check_output([h],input=b'6 4 0 3 18 1 20 0\n'))
    elif sys.argv[1]=='lock':freeze()
    else:solve()
