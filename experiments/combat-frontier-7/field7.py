"""Development-only panels. Preserve all internal streams on each entrance."""
from hub7 import *
from sensitivity7 import summarize,pool,raw
from scores7 import score
from delivery7 import expand
def main():
    parts=['adaptive','access0','access1','access2']
    sets=['repeat','size','mix','fair']
    labels=parts+[s+str(j) for s in sets for j in range(5)]
    s=','.join(labels)
    data=raw(s)
    byname={}
    def normalize(m,j):
        a=m.split('_')
        p=-2 if m.startswith('Pack_')and a[3]=='U'else -1
        assert int(a[p])==j
        a[p]='s'
        return '_'.join(a)
    ids=[r['id']for r,b in panel('hard')]
    for (label,m),rows in data.items():
        if label in parts:continue
        assert [r['id']for r in rows]==ids
        j=int(label[-1]);t=normalize(m,j)
        b=byname.setdefault(t,[])
        assert len(b)==j
        b.append(rows)
    assert all(len(t)==5 for t in byname.values())
    check=pool(byname)
    methods=['P','T','N','Fast','Plan','Uniform','Gap','More','Extra','Blind']
    standard=raw('standard')
    rows=[]
    for m in methods:
        div=([standard['standard',m]]*5 if m in ('P','T','N')else byname[normalize(expand(m),0)])
        for j,a in enumerate(div):
            assert [r['id']for r in a]==ids
            rows.extend(dict(r,arm=m,stream=j)for r in a)
    pairs=[(k,b)for k in ['Fast','Plan']for b in ('P','T','N')]+[('Plan',b)for b in methods[3:]if b!='Plan']+[('Extra','Fast')]
    point=score(rows,methods,pairs)
    for x in point:print(x['arm'],x['base'],*(round(x[k],4)for k in ('gain','low','high','won','noTop')))
    summarize('EXPERIMENTS',s)
    table('SEEDS',check)
    table('DEV_PAIRED',point)
    stamp('PHASE4B',dict(scope='development only. 226 fixed hard fights, five streams, one donor draw preserves cells, policies and all streams.',
         question='Can better allocation and complementary evidence help more than ordinary extra terminal samples?',
         first='Always default internal stream 0. Never select or prune streams after settlement.',
         candidates=dict(Fast=expand('Fast'),Plan=expand('Plan')),
         caution='Adaptive development. Bootstrap descriptive only. Timing under concurrent load. No claims of matched costs.'),
         extra=[D/(k+'.csv')for k in ('SEEDS','DEV_PAIRED','EXPERIMENTS')]+[H/'perf'/(s+'.gz')for s in labels],
         modules=['field7.py','delivery7.py'])
if __name__=='__main__':main()
