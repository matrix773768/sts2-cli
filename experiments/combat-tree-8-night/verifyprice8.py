"""Cold replay of stored conditional actions under their issued condition. No new choices."""
from blind8 import *
from fork8 import independent_key
def review(label,step=8):
    f=locked();base='reprices/'+label
    p=get(base+'/plan.json');m=p['details'];seq=entries()
    assert m['freeze']==digest(OUT/'freeze.json') and f['sha']==p['exe']and p['group']=='frozen'
    assert m['names']in [f['review']['main'],f['review']['secondary']]
    assert m['per_cell']in f['review']['per_cell']and p['depth']in f['review']['trials']
    taken=set();seen=set();tot=Counter();unissued=[]
    with closing(Host(f['tag']))as host:
        for i,r in enumerate(p['rows']):
            item=seq[r['k']]
            assert item['id']==r['slotid']and item['donor']==r['donor']and item['cell']==r['cell']
            if r['pick']=='hash':
                assert item['donor']not in taken
                taken.add(item['donor'])
            for k in range(0,p['depth'],8):
                path=f'{base}/f{i:03}/b{k:03}.gz'
                if not (OUT/path).exists():unissued.append([i,k]);continue
                block=get(path)
                assert len(block)==8
                for j,b in enumerate(block,k):
                    assert b['salt']==independent_key(label,i,j)and b['salt']not in seen
                    seen.add(b['salt'])
                    assert sorted(b['out'])==['E','U','first']
                    for a,u in b['out'].items():
                        move=r['menus'][r['i'if a=='U'else'j']]
                        assert u['actions'][:len(move)]==move and u['win']==(u['hp']>0)
                        tot['runs']+=1
                        if j%step!=step-1:continue
                        x=host.ask(seed=r['req']['seed'],prefix=r['req']['prefix']+r['front'],condition=b['salt'],tape=u['actions'])
                        assert x['entry']['key']==r['key']and x['won']==u['win']and x['hp']==u['hp']
                        assert x['drinks']==u['drink']and x['discards']==u['discard']and x['paid']==u['paid']
                        assert [row['a']for row in x['rows']]==u['actions']
                        assert sha(raw([row['paid']for row in x['rows']]))==u['trace']
                        assert sha(raw([row['k']for row in x['rows']]))==u['keys']
                        tot['checked']+=1;tot['moves']+=len(x['rows'])
    info(label,len(taken),len(seen),tot,'incomplete blocks',len(unissued))
    save(f'review/{label}.json',dict(label=label,at=now(),plan=digest(OUT/base/'plan.json'),n=len(p['rows']),hash_donors=len(taken),
        trials=p['depth'],observed=len(seen),incomplete=unissued,replay_stride=step,totals=tot))
if __name__=='__main__':review(sys.argv[1],*map(int,sys.argv[2:]))
