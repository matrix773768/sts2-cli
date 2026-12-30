"""Case-only conditional replays. Never used to select the online action.
The physical game is only consulted after committing a complete fragment."""
from onliness import *
from casestrong import PICKS
def sample_case(tag,group,series,version,keys,arms):
    cfg=registry()
    records=get('sample.json')['keys'];seen=[]
    with ExitStack()as ctx:
        probe=ctx.enter_context(closing(api.pv.g.Probe('g3')))
        judges=ctx.enter_context(closing(Client('b7')))
        hosts={a:ctx.enter_context(closing(Client(tag)))for a in arms}
        for key in keys:
            x=get(f'fixed/{series}/{key}.gz');r=x['r']
            assert r['group']==group and r['key']==key
            case=f'case/{version}/{key}.gz'
            if (OUT/case).is_file():continue
            v=ledger(x);q=query(r)
            donor=records[r['id']];opening=req(donor)
            prefix=get('base/'+r['id']+'.gz')['result']['tape'][:r['at']]
            assert opening['prefix']+prefix==q['prefix']
            def score(tape):
                full=prefix+tape
                frames=probe(**opening,actions=full,init=True)
                receipt=judges.wide(opening,ledger=full)
                assert frames[-1]['settled']==receipt['hp']
                fees=[sum(max(0,a-b)for a,b in z['paid'])for z in frames[1:]]
                assert fees==receipt['fees']
                assert all(0<=i<len(g['detail'])and h['index']==i for i,g,h in zip(full,frames[:-1],frames[1:],strict=True))
                ops=[g['detail'][j]for g,j in zip(frames[r['at']:-1],tape,strict=True)]
                return dict(won=receipt['hp']>0,hp=receipt['hp'],paid=sum(fees[r['at']:]),whole=sum(fees),
                    fees=fees[r['at']:],tape=tape,ops=ops,turns=[g['board']['turn']for g in frames[r['at']:-1]],
                    drink=sum(z.startswith('DrinkPotion')for z in ops),digest=sha(raw(receipt)))
            outcome={};fixed={}
            for name,m in arms.items():
                a=cfg[name]
                with apply(a):z=hosts[name].wide(q,step_d=r['idx'],fuel=580*a['budget'])
                assert 'tape'in z,str(z)[:250]
                s=z['rows'][0]['s']
                j=v[m][2];assert j==s['j']and menu(x)==[p[0]for p in s['menu']]
                fragment=menu(x)[j];k=len(fragment)
                assert z['tape'][:k]==fragment
                assert z['rows'][k-1]['queue']==0
                for row in z['rows']:
                    if row['s']:decision(row['s'],Counter())
                a=score(z['tape']);assert (a['hp'],a['paid'])==(z['hp'],z['paid'])
                outcome[name]=dict(m=m,j=j,start=v[m][1],ns=z['rows'][0]['ns'],wall=z['wall'],witness=z,summary=a)
                if str(j)in fixed:continue
                if len(z['tape'])==k:fixed[str(j)]=a;continue
                after=dict(q,prefix=q['prefix']+fragment)
                y=judges.wide(after,step_d=r['idx']+1,fuel=58000)
                assert 'tape'in y
                b=score(fragment+y['tape'])
                assert b['hp']==y['hp']and sum(b['fees'][k:])==y['paid']
                fixed[str(j)]=b
            save(case,orjson.dumps(dict(key=key,tag=tag,series=series,r=r,common=prefix,live=outcome,b7=fixed)))
            info(key,[(n,o['j'],o['summary']['hp'],o['summary']['paid'],fixed[str(o['j'])]['hp'])for n,o in outcome.items()])
if __name__=='__main__':
    tag,group,series,version,keys=sys.argv[1:]
    sample_case(tag,group,series,version,PICKS if keys=='pick'else keys.split(','),
      dict(same=2,sibling=12,brake=13)if group=='explore'else dict(same=2,sibling=12,brake=13,cap9=17))
