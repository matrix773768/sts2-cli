"""Fixed prefix intervention. Historical rows are used only by the reader."""
import subprocess,sys
from common9 import *
from fractions import Fraction as F
sys.path.append(str(HERE.parent/'combat-tail-lab'))
from ledger import parse,UNIT

def request(query):
    cp=subprocess.run([EXE],input=query+'\n',capture_output=True,text=True)
    if cp.returncode:raise RuntimeError(cp.stderr[-950:])
    lines=cp.stdout.splitlines()
    assert lines.pop()=='end'
    return lines

def stop(v,n):
    cfg=[18000,42000,n,1,2]
    lines=request('stop '+wire(v)+' '+' '.join(map(str,cfg)))
    z=dict(cfg=cfg,witness=[],snap=[],edit=[])
    for line in lines:
        if line[:2]in ('N ','R '):z['witness'].append(line);continue
        name,*a=line.split()
        if name in ('edit','snap'):z[name].append(list(map(int,a)))
        else:z[name]=list(map(int,a))
    assert 'verify'in z
    return z

def steps(v,z):
    nodes=parse(z)
    old,new=z['verify'][10:12]
    assert bytes(v['path'])==nodes[old].path==nodes[new].path
    assert nodes[old].upper==z['plan'][-1] and nodes[new].upper==z['repair'][5]
    values={};by={}
    for i,k in nodes.items():
        assert not k.net and k.raw==k.upper
        t=k.fee+sum((w*values[j] for j,w in k.edges.items()),F())/k.den
        assert F(k.lower,UNIT)<=t<=F(k.upper,UNIT) and F(k.upper,UNIT)-t<F(1,1000000)
        values[i]=t
    s={row[0]:row for row in z['snap']}
    assert sorted(s)==list(range(len(s))) and s[0][4]==old and s[len(s)-1][4]==new
    changes={u[0]:u for u in z['edit']}
    assert len(changes)==z['repair'][3]
    for i in range(1,len(s)):
        assert s[i][3]<=s[i-1][3]
        if i not in changes:assert s[i][3]==s[i-1][3]
        else:assert changes[i][4]>changes[i][5] and changes[i][1]==s[i-1][4]
    passed=next((i for i,row in s.items() if row[3]<=z['lower'][0]+2*UNIT),None)
    first=min(80,len(s)-1,passed if passed is not None else len(s)-1)
    return s,dict(initial=str(values[old]),final=str(values[new]),old_at=first,pass_at=passed,
        old_U=s[first][3],new_U=s[len(s)-1][3],lower=z['lower'][0],tries=len(s)-1,
        edits=len(changes),base_ns=z['plan'][5]+z['lower'][6],check_ns=z['verify'][12]+z['lower'][7])

def execute(label,mode,ids,*extra):
    pool=eligible()
    mapped=csvread(LAB/'MATCHED.csv')
    if ids=='priced':ids=[int(r['j'])for r in mapped if r['free_ev']]
    elif ids=='known':ids=[j for j,v in pool.items()if v['group']=='known']
    elif ids=='rest':ids=[int(r['j'])for r in mapped if r['free_ev']and r['group']!='known']
    else:ids=list(map(int,ids.split(',')))
    assert len(ids)==len(set(ids))
    store(label+'/lock.json',dict(binary=hashfile(EXE),args=sys.argv[1:],ids=ids))
    for j in ids:
        v=pool[j];path=f'{label}/{j}.gz'
        if (OUT/path).exists():continue
        if mode=='stop':
            rec=stop(v,int(extra[0]))
            store(path,rec)
            print(j,v['rank'],rec['plan'][0],rec['repair'][2:4],round(rec['repair'][5]/1e9,5))
        else:
            assert mode=='exact'
            lines=request('exact '+wire(v)+' '+' '.join(extra))
            store(path,dict(lines=lines))
            print(j,v['rank'],[a[:155]for a in lines if a.startswith(('root ','fail '))])
if __name__=='__main__':execute(*sys.argv[1:])
