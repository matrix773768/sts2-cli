from cards import *
def main():
    safe();src=Z/'main/forks.json';s=read(src);q=read(Z/'scale.json')
    rows=[]
    for ref in s['refs']:
        o=fast(ref);r=o['r'];assert o['certified'] and len(o['results'])==q['k']
        if r['group']=='control' or r['direction']!='forward':continue
        dy=sum(a['runs']['alternative']['Y']-a['runs']['current']['Y'] for a in o['results'])/q['k']
        rows.append((dy,r['rank'],r))
    n=q['confirm']//2
    selected=sorted([x for x in rows if x[0]>0],key=lambda x:(-x[0],x[1]))[:n]+sorted(x for x in rows if x[0]<0)[:n]
    print('n',len(selected),flush=True)
    print(stable(Z/'confirm/allocation.json',dict(roots=[r for _,_,r in selected],discovery={r['id']:d for d,_,r in selected},
        main=pin(src),code=sha(Path(__file__)),plan=pin(Z/'scale.json'))))
if __name__=='__main__':main()
