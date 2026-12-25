"""Descriptive splits of the sealed Fuzzy evidence. No new sampling."""
from tables3 import *
def main():
    groups={}
    for a in (1,7,13,25,27):
        for row in rows('COPIES'):
            if row['i']=='0' and int(row['a'])==a:
                groups[a,int(row['seen'])]=F(row['conditional'])
        if a!=1:
            letters={7:'H0',13:'I0',25:'F',27:'V'}
            counting=defaultdict(F)
            for row in rows('OPENING'):
                if row['i']=='0'and int(row['a'])==a and row['hand'].count(letters[a][0])==2:
                    numbers={s.split().count(letters[a])for s in row['proven'].split('|')}
                    counting[tuple(sorted(numbers))]+=F(row['joint'])/F(5,39)
            assert sum(counting.values())==1
            print('optimal uses',a,dict(counting))
        if a in (1,7):
            data=read(bestfile(0,a))
            for arm in 'PW':
                g=defaultdict(list)
                for y in data:
                    if y['arm']!=arm:continue
                    p=y['log'][0];g[p['start'][1][4]].append([y['loss'],p['act'].count('H0'),float(F(p['lo']))])
                for j,y in sorted(g.items()):
                    print(a,arm,j,len(y),'sum loss/uses/excess',np.array(y).sum(axis=0))
    x=groups
    parts=[sum(w*(x[1,j]-x[7,j])for j,w in enumerate([F(7,12),F(5,12)])),
           (F(25,39)-F(5,12))*(x[7,0]-x[7,1]),F(5,39)*(x[7,1]-x[7,2])]
    assert sum(parts)==values()[0,1]-values()[0,7]
    print('mix',list(map(float,parts)))
    for arm in 'PW':
        y=[r for r in rows('DECISIONS')if int(r['i'])<5 and 7<=int(r['a'])<=27 and r['arm']==arm]
        print(arm,{k:sum(int(r[k])for r in y)for k in 'segments miss complete prefix_only selected_opt executed_opt available absent deviated unclear'.split()})
        t=[r for r in rows('MARGINAL')if r['group']=='second' and F(r['m'])>0]
        print(len(t),sum(float(r[arm])>0 for r in t),sum(float(r[arm+'_lo'])>0 for r in t))
if __name__=='__main__':main()
