"""Consolidate only the declared development trajectories. Keep ablations separate."""
from report12 import *
def run():
    verify()
    cases=[]
    for label in ('base','risk1','risk2','clean1','more','low1','low2','second1','widechecks','stress'):
        for p in sorted(((prev.OUT/'dev/expanded')if label=='base'else OUT/'dev'/label).glob('*.gz')):
            c,j=p.stem.split('-')
            if c not in CELLS or c[0]=='2'and label=='base' or label=='base'and int(j)>=192:continue
            a=read(p)
            if label=='base'and a['bars']:continue
            key='scout/'+p.name
            has=(ten.OUT/key).exists()
            if has:
                b=ten.get(key);assert b['cell']==c and b['j']==int(j)
            z=a.get('result',a)
            failed=a.get('failed','')
            hp=z.get('hp',z.get('math',{}).get('settled'))
            if not failed:assert hp is not None
            row=dict(version=label,cell=c,j=int(j),codec='M'if 'math'in z else 'H',
                hp=hp if hp is not None else '',p=b['settled']if has else '',gap=failed,
                foe='|'.join(a['foe']),ms=round(a.get('tree_ns',z.get('wall',0))/1e6,3))
            cases.append(row)
    export('DEVELOPMENT.csv',cases)
    out=[]
    for version,cell in sorted({(q['version'],q['cell'])for q in cases}):
        selected=[q for q in cases if (q['version'],q['cell'])==(version,cell)]
        ok=[r for r in selected if not r['gap']]
        pair=[r for r in ok if r['p']!='']
        out.append(dict(version=version,cell=cell,n=len(selected),complete=len(ok),victories=sum(a['hp']>0 for a in ok),paired=len(pair),
            win=sum(a['hp']>0 for a in pair),pwin=sum(a['p']>0 for a in pair),diff=round(mean(a['hp']-a['p']for a in pair),4) if pair else '',
            ms=round(mean(a['ms']for a in ok),3)if ok else ''))
    export('PILOT.csv',out)
    for x in out:
        if x['cell']=='1Boss' or x['version']=='stress':info(x)
if __name__=='__main__':run()
