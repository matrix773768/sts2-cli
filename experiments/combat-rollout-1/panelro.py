"""Use only membership, representation and b7 prefix cuts from the DEV archive."""
from envro import *
import panelss as panel
from panelss import hp,api,register8,closing,ExitStack,setting,req,conf,lanes
import random,json,math,statistics
api.pv.ac.OUT=api.pv.h.OUT=hp.live.OUT=OUT
api.p.guard=guard
class Client(panel.old.Client):
    def __init__(self,tag='b7'):
        super().__init__('b7')
        self.tag=tag
        if tag!='b7':
            d=(ss.OUT if tag in ('judge1','release1')else OUT)/'bin'/tag
            self.path=d/'tree9.exe'
            assert digest(self.path)==read(d/'pin.json')['exe']
def check():
    verify()
    assert digest(hp.ft.G1)==BIND['weights']and digest(hp.live.b9.network())==BIND['model']
    assert '77 passed; 0 failed'in (parent.OUT/'hive3/tests.txt').read_text()
def base(r):return ss.get('base/'+r['id']+'.gz')
def query(r):
    q=req(r)
    if r.get('at'):q['prefix']+=base(r)['result']['tape'][:r['at']]
    return q
def points(rows):
    for r in rows:
        a=base(r)
        for v in a['roots']:
            yield dict(r,key=r['id']+'-'+str(v['idx']),idx=v['idx'],turn=v['turn'],at=v['at'])
def plan():
    check()
    book=nine.old.get('registry.json')
    assert book['use'].startswith('dev unrestricted research')
    reg=book['worlds'];s=ss.get('sample.json')
    names=[register8.ids.four(v)for v in reg['dev']]
    tot=set().union(*names)
    assert len(tot)==4*len(names)==768
    assert all(not register8.ids.four(v)&tot for k in reg if k!='dev' for v in reg[k])
    hard=['w0682Elite','w0472Boss','w0751Boss']
    split={}
    for group,units in [('dev',[5,5,3,3,2,2,2,2]),('retest',[9,9,6,6,3,3,2,2])]:
        source=['held']if group=='dev'else ['explore','tune']
        allowed=[s['keys'][k]for t in source for k in s['roles'][t]]
        chosen=[];used=set()
        cells=['1Boss','2Boss','1Elite','2Elite','1Normal','2Normal','1Weak','2Weak']
        def take(r,domain='H'):
            assert r['donor']==sha(raw(reg['dev'][r['i']]))[:16]
            if r['i']in used:return False
            old=base(r)
            if old.get('result',{}).get('arm')!=domain:return False
            assert old['status']=='complete'
            used.add(r['i']);chosen.append(dict(r,phase=group,arm=domain,base=digest(ss.OUT/'base'/(r['id']+'.gz'))))
            return True
        # Select the rare cells first. All H selections within a phase use unique donors.
        for j in [6,4,3,2,7,5,0,1]:
            n=units[j]
            for r in sorted([x for x in allowed if x['cell']==cells[j]and x['id'] not in hard],key=lambda q:sha(raw(['ro1',q['id']]))):
                if group=='dev' and r['i']in (68,47,75):continue
                if take(r):n-=1
                if not n:break
            assert not n,(group,cells[j],n)
        chosen.sort(key=lambda r:sha(raw([231,r['id']])))
        split[group]=list(chosen)
        if group=='dev':
            chosen.clear()
            for k in hard:assert take(s['keys'][k])
            split['hard']=list(chosen)
            chosen.clear()
            for c in ['1Boss','1Elite','1Weak']:
                assert any(take(r,'M')for r in allowed if r['cell']==c)
            split['M']=list(chosen)
    assert set(x['i']for x in split['retest']).isdisjoint(x['i']for g in ['dev','hard','M']for x in split[g])
    for g,t in split.items():info(g,len(t),len(list(points(t))),Counter(x['cell']for x in t))
    info(save('sample.json',dict(at=now(),split=split,aliases=len(tot),registry=REG,
       rule='Historical TREE8 unrestricted DEV only. SS1 held for development plus 3 case donors and M regression. SS1 explore/tune for re-test. Hash within cell, no outcome criteria. Opening and first decision turn >=2.')))
def entries(group):
    if group=='retest':assert (OUT/'freeze.json').is_file()
    return [dict(r,phase=group)for r in get('sample.json')['split'][group]]
def roots(group):
    rows=list(points(entries(group)))
    if group=='hard':rows=[r for r in rows if r['key']!='w0751Boss-0']
    if group=='dev':
        first=[]
        for c in ['1Boss','2Boss','1Elite','2Elite','1Normal','2Weak']:
            first+= [r for r in rows if r['cell']==c][:2]
        rows=first+[r for r in rows if r not in first]
    return rows
if __name__=='__main__':plan()
