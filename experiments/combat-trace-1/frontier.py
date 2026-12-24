"""Write the three disjoint parts of budget_frontiers. One line per native count."""
import csv,io
from trbase import *
def table():
    out=io.StringIO(newline='')
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['run','bucket','position','parent_t','prefix','remaining_code','action','instance','slot','cost','choice_pending'])
    for key,d in read(PUBLIC)['runs'].items():
        es=d['events']
        nodes={e['at']:e['state']for e in es if e['type']in ('init','after')}
        paths={e['at']:e['path']for e in es if e['type']=='step'}
        paths[0]=[];names=d['names']
        def row(t,j,kind,pos):
            s=d['states'][nodes[t]]
            k,a,target=d['actions'][s['menu'][j]]
            inst=cost=slot=''
            if k=='card':
                c=d['cards'][s['hand'][a]];inst=s['instances'][a];cost=c['cost'];slot=a
                title=names[c['id']]+'+'*c['level']
            elif k=='choice':title='选'+names[s['choice']['options'][a][0]]
            elif k in ('drink','discard'):title=('喝'if k=='drink'else'弃')+names[s['potions'][a]];slot=a
            else:assert k=='end';title='结束回合'
            return [key,kind,pos,t,' '.join(map(str,paths[t])),j,title,inst,slot,cost,int(s['choice']is not None)]
        f,=[e for e in es if e['type']=='finish']
        todo=[row(t,j,'queue',n)for n,(t,j,*_) in enumerate(f['queue'],1)]
        skip=[(e['at'],j) for e in es if e['type']=='order'for j in e['order'][1+e['take']:]]
        todo.extend(row(t,j,'capacity',n)for n,(t,j) in enumerate(skip,1))
        if any(e['type']=='stop' and e['why'].startswith('budget')for e in es):
            t=f['at'];s=d['states'][nodes[t]]
            choices=[row(t,j,'interrupted',1)for j in range(len(s['menu'])) if j!=s['mask']]
            v=choices[0][:5]+[' / '.join(str(z[p])for z in choices)for p in (5,6)]+['','','',choices[0][-1]]
            todo.append(v)
        assert len(todo)==d['stats']['budget_frontiers']==f['budget']
        w.writerows(todo)
    return out.getvalue()
if __name__=='__main__':
    s=table();assert len(s.splitlines())==622
    if (D/'SEAL.json').exists():assert (D/'FRONTIER.csv').read_bytes()==s.encode()
    else:put(D/'FRONTIER.csv',s)
    print('621 units')
