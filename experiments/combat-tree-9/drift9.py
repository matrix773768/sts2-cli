"""Diagnostic only. Compare exact native action indices on the shared prefix."""
from review9 import *
def compare(x,u):
    j=next((j for j,(l,r)in enumerate(zip(x['tape'],u['tape']))if l!=r),None)
    if j is None:
        assert x['tape']==u['tape']and x['settled']==u['settled']
        return None
    i=next(t for t in reversed(range(j+1))if x['rows'][t]['s'])
    assert x['projection'][:j+1]==u['projection'][:j+1]
    s=x['rows'][i]['s'];p=s['prices']
    selected=p[s['win']]
    started=any(z[0][:j-i+1]==u['tape'][i:j+1]for z in p)
    compatible=[k for k,z in enumerate(p) if len(z[0])>j-i and z[0]==u['tape'][i:i+len(z[0])]]
    assert len(compatible)<=1
    q=p[compatible[0]]if compatible else None
    assert not q or started
    return dict(step=j,root=i,turn=x['rows'][i]['t'],root_change=int(s['first']!=s['win']),
      immediate=int(started),segment=int(bool(q)),initial_pref=int(s['first']in compatible),group=s['mass'][0][10],
      E_static=round(selected[1],6),E_final=round(selected[2],6),
      competitor_static=round(q[1],6)if q else '',competitor_final=round(q[2],6)if q else '')
def run(tag):
    locked(tag)
    out=[];stat=defaultdict(Counter);borrowed=Counter();none=Counter();imbalance=Counter()
    for it,rec in collection(tag):
        slot=it['slot'];e=rec['arms']['E'];cell=it['cell']
        if e['status']!='FULL':continue
        x=get(f'{tag}/fixed/E/{slot}.gz')['result']
        n=read(OUT/f'review/{tag}/counts/{slot}.gz')['counts']
        for k in ('m','g','rejoined','returns'):none[k]+=int(not n[k])
        for k,v in e['borrow'].items():borrowed[k.split('/')[0]]+=v
        for r in x['rows']:
            s=r['s']
            if not s:continue
            order=sorted(range(len(s['prices'])),key=lambda j:s['prices'][j][2])
            imbalance['rank1_eps']+=s['win']!=order[0]
            if s['kind']=='shallow':
                imbalance['budget_shallow']+=int(s['budget'])
                imbalance['no_budget_shallow']+=int(not s['budget'])
            imbalance['one_menu_among_multiple_legal']+=int(len(order)==1 and s['legal']>1)
            imbalance['has_rollback']+=bool(s['work']['rolled'])
        for a in 'PU':
            v=rec['arms'][a]
            if v['status']!='FULL' or bool(e['won'])==bool(v['won']):continue
            u=get(f'{tag}/fixed/{a}/{slot}.gz')['result']
            d=compare(x,u);assert d
            label='save'if e['won']else'loss'
            out.append(dict(slot=slot,cell=cell,enc=rec['enc'],versus=a,result=label,**d))
            for key in ('all',cell):
                c=stat[a,key,label];c.update(n=1,immediate=d['immediate'],segment=d['segment'],preferred=d['initial_pref'],root_change=d['root_change'],t1=int(d['turn']==1))
    exclusive(DOC/'FLIPS.csv',csvbytes(out))
    exclusive(OUT/f'review/{tag}/flips.json',dict(counts={'/'.join(k):v for k,v in stat.items()},without=none,borrow=borrowed,flags=imbalance))
    info('instrumentation',imbalance,none,borrowed)
    for k,v in stat.items():
        if k[1]=='all' or 'Boss'in k[1]:info(k,v)
if __name__=='__main__':run(sys.argv[1])
