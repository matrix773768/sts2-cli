"""Short contexts as observable instruments. Supports from deterministic, already certified local bridges."""
from lab import *
import tabletop as e
V=D/'response'
A='Anger IronWave Taunt Uppercut Thunderclap Squash Bash Tremble Putrefy'.split()
C='Break Assassinate Expose Fear BeamCell Shockwave KnowThyPlace GammaBlast Comet FallingStar TwinStrike Deflect StrikeSilent Dash'.split()
SENSE='DefendIronclad StrikeIronclad Dismantle Bully Dominate'.split()
OP=['MoltenFist']
def both(names):return [q+'+'*i for q in names for i in [0,1]]
def create():
    table={}
    catalog=e.call(0,'catalog',[])
    assert catalog==e.call(1,'catalog',[])
    for c in catalog:
        if c['id'] not in A+C+SENSE+OP:continue
        for u,f in enumerate(c['forms']):
            assert c['on']and not f['unplayable']and f['cost']>=0
            table[c['id']+'+'*u]=[2*c['idx']+u,f['cost'],f['attack'],f['block']]
    assert len(table)==len(both(A+C+SENSE+OP))
    return table
def project(x):
    return [x[3],x[4],x[5],x[2],x[6],x[7],x[1]]
def read(rows):return {str(x[0]).lstrip('0'):project(x)for x in rows}
def effect(u,v):
    a,b,c,d,f,g,h=u
    return [a-v[0],b+c-v[1]-v[2],v[3]-d,v[4]-f,v[5]-g,h-v[6]]
def prefix(tag,requests,seed):
    deck=js(V/'face.json')
    cc=[e.cmd(seed+i,[deck[k]for k in seq],x)for i,(seq,x)in enumerate(requests)]
    traces=e.dual('response/'+tag,cc,'tree')
    answers=[];errors=[]
    for i,((seq,x),rows)in enumerate(zip(requests,traces)):
        record=read(rows)
        path='1234'[:len(seq)]
        if path not in record:
            errors.append([i,seq,x,list(record)])
            answers.append(None);continue
        answers.append([record[path[:i]]for i in range(len(path)+1)])
    if errors:print('incomplete',tag,len(errors),[q[1]for q in errors[:2]])
    return answers
def run():
    put(V/'face.json',create())
    x=[8,80,0,3,0,0,0,0,0]
    requests=[([j],x) for j in both(SENSE)]
    probes=[[a,b] for a in both(A) for b in both(SENSE)]
    requests.extend([(r,x)for r in probes])
    turns=prefix('old',requests,95251901)
    assert all(turns)
    table0=[];z={}
    for (seq,_),tree in zip(requests,turns):
        code=seq[0] if len(seq)>1 else ''
        last=seq[-1]
        y=effect(*tree[-2:])
        z[code,last]=y
        table0.append(dict(lead=code,probe=last,cost=y[0],harm=y[1],block=y[2],strength=y[3],dexterity=y[4],self_loss=y[5]))
    for j in both(SENSE):
        print(j,z['',j],[sorted(set(z[k,j][i]-z['',j][i]for k in both(A)))for i in range(6)])
    for k in both(A):
        print(k,[z[k,j][1]for j in SENSE],z[k,'Dominate'][3],z[k,'Dominate+'][3])
    table('response-old',table0)
    put(V/'old.gz',dict(requests=requests,observed=turns))
if __name__=='__main__':
    with job('response-probe'):run()
