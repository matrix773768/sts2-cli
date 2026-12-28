"""Post-lock mechanism diagnosis only. Every first non-closed Y handoff, plus low-cost earlier closed roots."""
from price5 import *
def plan():
    selected=[]
    for i in range(512):
        v=get(f'math/{i}.gz')['games']['E-Y']
        for t in v.get('J',[]):
            if t[2]==0 and t[3]<t[4]:selected.append([i,'Y',t[0]])
    assert len(selected)==14
    extra=[(x['pos'],'early',x['at'])for x in get('score/entries.gz')
        if x['arm']=='Y' and x['hi']==x['lo'] and x['hi']and F(x['hi']).denominator>1 and x['pos']!=16]
    print('post hoc',len(extra),len(selected))
    save('checks/focus-plan.json',dict(items=selected+extra,explanation='diagnosis of all 14 non-exact switches and 20 other fractional second turn prices. No new games, no use for takeover.'))
def check():
    lock()
    todo=get('checks/focus-plan.json')['items']
    def lane(l):
        with serve()as p,old.serve('v1',MODELS)as base,old.serve('v35p')as tr,ref()as drv:
            rows=group('test')
            for pos,tag,j in todo[l::3]:
                file=f'prices/{tag}-{pos}-{j}.gz'
                if not (OUT/file).exists():
                    q=case(p,base,tr,drv,pos,tag,j,1300,False)
                    save(file,q)
                else:q=get(file)
                t=q['summary'];print(pos,tag,t['l'],t['h'],t['base'],t['picked'],t['limit'])
                if tag!='Y':continue
                rec=get(f'math/{pos}.gz')
                r=rows[pos//4];v=rec['games']['E-Y']
                s=replay(tr,r,rec['ticket'],v)[j]
                assert tuple(s)==tuple(q['states'][q['idx']])
                result=band(p,r,s,len([z for z in v['R']if z[0]==j]),1)
                req=v['J'][-1]
                assert result['O'][0][1:3]==req[3:5]
                ok=Reader(drv,r).inspect(s,result)
                assert ok['worst']==req[6]
                save(f'checks/y/{pos}.gz',dict(j=j,result=result,ok=ok))
    with ThreadPoolExecutor(3)as pool:list(pool.map(lane,range(3)))
def combine():
    rows=[]
    for f in sorted((OUT/'checks/y').glob('*.gz')):
        pos=int(f.stem);z=get(f)
        t=get(f"prices/Y-{pos}-{z['j']}.gz")['summary'];amt=F(z['ok']['value']);b=t['base']
        if not b and (OUT/f'deeper/{pos}.gz').is_file():
            after=get(f'deeper/{pos}.gz')
            assert after['summary']['j']==z['j']
            b=after['summary']['base']
        l,h=z['result']['O'][0][1:3]
        assert F(l,Q)<=amt<=F(h,Q)
        gain=F(b)-amt if b else None
        rows.append(dict(pos=pos,j=z['j'],lo=str(F(l,Q)),hi=str(F(h,Q)),Xlo=t['l'],Xhi=t['h'],policy=str(amt),base=b,
                 saved=''if gain==None else str(gain),nodes=z['ok']['count']['decisions'],worst=z['ok']['worst']))
    assert len(rows)==14;table('TIGHT.csv',rows)
    print([(r['pos'],r['saved'])for r in rows])
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
