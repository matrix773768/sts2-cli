"""Replay selected U returns in the independent TREE-3 conditional observer."""
from swap_f6 import *
def replay(name,n):
    setup()
    start=tick();tot=0;checked=[]
    with closing(port.Paired())as obs:
        for group in ('roots','deep'):
            for path in sorted((W/group/'J').glob('*.gz')):
                z=get(path);w=z['result']['world']
                for l in w['search_log']:
                    f=l['f6'];j=l['step']
                    if 'offline'not in f:continue
                    plan=f['offer']['offline'];special=f['shadow']or plan['extra']
                    if not special and n==1:continue
                    ticket_ids=range(24)if special and n>1 else [0,8]
                    if n==1:ticket_ids=[8]
                    for word,line in zip(plan['joint'],f['offline'],strict=True):
                        for k in ticket_ids:
                            r=line[k];seq=w['tape'][:j]+r['tape']
                            frames=paired(obs,z['b'],seq,j,plan['keys'][k])
                            assert frames[-1]['settled']==r['hp'],(path.name,j,word,k,r['hp'],frames[-1].get('settled'))
                            assert [v['index']for v in frames[1:]]==seq
                            moves=port.evidence(frames[j:],r['tape'])
                            assert moves['drink']==r['potions'],(path.name,j,word,k,moves['drink'],r['potions'])
                            checked.append([group,path.stem,j,word,k,r['hp'],sig(moves)])
                            tot+=1
                print(path.stem,tot,round((tick()-start)/1e9,1),flush=True)
    record(W/(name+'.gz'),dict(wall=tick()-start,n=tot,checked=checked))
if __name__=='__main__':replay(sys.argv[1],int(sys.argv[2]))
