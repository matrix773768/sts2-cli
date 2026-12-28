"""Cross-engine timing of a real end-turn primitive. No outcome-based entry selection."""
from treeops5 import *
import native5
def compare_end():
    a=native5.start('live1');rows=[];c=Counter();examples=[]
    with tree('step1',[])as p:
        for split in ('transfer','review'):
            roster=get(split+'/selection.gz')['normal']
            for i,r in enumerate(roster[:16]):
                s=r['state'];off=r['offset']
                q=dict(seed=r['seed'],actions=get(f"prefix/{r['index']}.gz")['actions'][:off],cmd='gather',
                   points=[dict(off=off,act=1,enc=r['enc'],tickets=[number('boundary',r['entry'])],audit=True,select=0,cap=96)])
                v=native5.ask(a,q)['rows'][0]
                if 'error'in v:c[v['error']]+=1;continue
                end=next(x for x in v['rows']if v['actual']['menu'][x['path'][0]]=='EndTurn')
                assert len(end['path'])==1
                z=request5(p,r,'pivot5',[0,0,0,0,0,0,60000,0,9,0,0,0,1])
                fee,n,*state=z['A'][0];assert z['R'][0]==s
                h=state[3:];b=end['z']
                item=dict(split=split,i=i,enc=r['enc'],kind=end['kind'],math=fee,native=end['c'],draw=n,
                    end_hp=None if not b else b['hp'],unbounded=s[124]==0,actual=v['actual']['board']['hp'])
                if b:
                    slot=0
                    if r['code'][0]==118:
                        slot=next(k for k,x in enumerate(b['enemies'])if x['kind']=='MonsterId("Fogmog")')
                    item.update(hp0=h[0],native0=b['enemies'][slot]['hp'],native_slot=slot,energy=h[18],native_en=b['energy'],
                        enemies_math=' '.join(map(str,h[:3]+[h[57]])),enemies_actual=' '.join(str(t['hp'])for t in b['enemies']))
                rows.append(item)
                if end['kind']=='start':
                    assert end['c']==fee and item['native0']==h[0],item
                c[end['kind']]+=1;examples.append(dict(q=q,end=end,primitive=z['A'][0]))
    assert native5.close(a)==0
    print(c,Counter((r['kind'],r['math']==r['native'])for r in rows))
    save('boundary.gz',examples);table('BOUNDARY.csv',rows)
if __name__=='__main__':compare_end()
