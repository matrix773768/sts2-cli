"""Timing and value of layered conditioning using the earlier immutable executables."""
from online import *
from bench import EXEC
ROOT=W/'layers'
def test(a):
    hp=verify()['hp'][0];ROOT.mkdir(exist_ok=True)
    for exe in ('duo2','grid3'):
        for m in ('D21','D31','D32'):
            o=ROOT/f'{exe}-{a}-{m}.csv'
            t=EXEC(exe,'bench',8,a,24,13,2,m,ROOT/f'{exe}-{a}-{m}-time.csv',hp)
            vals=[int(q[7])for q in csv.reader(t.splitlines())]
            ms=mean(vals)/1e6
            print(a,m,exe,round(ms,2),flush=True)
            if ms>3000:continue
            if now()>HAND:return
            result=EXEC(exe,'flow',8,a,24,13,0,m,o,hp)
            row=next(csv.reader(result.splitlines()))
            v=next(float(F(w['value']))for w in rows(OLD/'SEA-ROOTS.csv')if int(w['a'])==a and w['hp']==hp)
            p=read(o.with_suffix('.run'))
            assert not float(row[5])
            if m=='D21'and exe=='duo2':
                u=next(r for r in rows(DOC/'REPLAN-ROOT.csv')if int(r['a'])==a and r['hp']==hp and r['method']==m)
                assert u['J']==row[4]
            print(a,m,exe,round(float(row[4])-v,6),round(p['elapsed'],2),p['peak'],flush=True)
if __name__=='__main__':
    for a in [15,20,3,6]:test(a)
