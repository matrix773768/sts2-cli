"""Post hoc public-state diagnosis. No new transfer entrants or full trajectories."""
from explain3 import *
from pilot3 import qpair

def run():
    cfg=valid()
    out=[]
    studies=['21994','19426','1090','24586','29834','18850','15994','26938']
    with ExitStack() as stack:
        hosts={a:stack.enter_context(service(BUILD,a)) for a in ['G1','F2a','G2a','F3a','G3a']}
        for r in sel('L',cfg):
            rank=r['rank']
            if rank not in studies:continue
            menu={a:send(h,'menu',r,*r['state'],'G',12,24) for a,h in hosts.items()}
            selected={a:v['D'][0][2] for a,v in menu.items()}
            options=menu['G1']['A']
            assert all([l[:11] for l in vv['A']]==[l[:11] for l in options] for vv in menu.values())
            z={}
            baseline=load('L',r)
            for a,h in hosts.items():
                if a.startswith('F'):continue
                z[a]=qpair(h,r,r['state'],1,384,r['key'],selected.values(),'diagnostic-v1')
            for j in sorted(set(selected.values())):
                item=options[j]
                v=dict(rank=rank,enemy=r['enemy'],hp=' '.join(map(str,r['state'][3:6])),potions=' '.join(r['pots']),width=len(options),
                    index=j,path=spell(item),drink=pot(item),draw=early(item),fee=item[3],selected=' '.join(k for k in hosts if selected[k]==j))
                for a in hosts:
                    v[a+'_total']=menu[a]['A'][j][-1]/1000
                    if a in z:
                        shifts=[next(row for row in part['rows'] if row[0]==j)[5:] for part in z[a]]
                        assert min(map(min,shifts))>=0
                        v[a+'_batch1'],v[a+'_batch2']=map(mean,shifts)
                        v[a+'_cost']=mean(map(mean,shifts))
                out.append(v)
            save('examples/'+rank+'.gz',dict(menu=menu,shifts=z))
    table('CASES.csv',out)
    print('first fragments',len(out))
if __name__=='__main__':run()
