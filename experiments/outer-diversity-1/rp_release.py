"""Patch only a demonstrably inconsistent charge. Isolate underidentified discounts from certified use."""
from current import *
def main():
    safe();base=read(Z/'main.json');test=read(Z/'main-test.json')
    assert test['counts']['n']==65536 and not test['issues']
    checks=read(Z/'pricing.json')['checks']
    ambiguous={(v['id'],v['t']) for v in checks if len(v['offers'])!=1}
    bank=Effective();review=Independent();changed={};unknown={};matches=defaultdict(list)
    for f in set(v['floor'] for v in checks):
        for n in bank.pos[str(f)+'/1']:
            offset=int(n);before=sampler.Bank.get(bank,offset);key=before[0],before[1]
            if key in ambiguous:unknown[offset]=key
            elif key in bank.prices and before!=bank.get(offset):changed[offset]=key
    assert len(changed)==1 and len(unknown)==41
    out=[];hold=[];updates=[];actions=0
    for p,r in enumerate(base['parts']):
        safe();data=load(r);any_patch=False
        for j,g in enumerate(data['rows']):
            i=g['group']
            for t,(off,x,y) in enumerate(g['events']):
                if off in unknown:hold.append([i,t,*unknown[off]])
                if off not in changed:continue
                any_patch=True
                corrected=sampler.draw(bank,i,g['main'])
                assert corrected['events']==g['events']
                data['rows'][j]=corrected
                menus=review.roll(corrected)
                for raw,new in zip(g['proposals'],corrected['proposals']):
                    assert raw['ops'][:t]==new['ops'][:t]
                    review.check(corrected,new,menus)
                    assert not review.gate([new['snaps'][0],new['snaps'][2]])[0]
                    actions+=len(new['ops'])
                    updates.append(dict(group=i,t=t,offset=off,arm=new['arm'],old=raw['ops'][t][:5],current=new['ops'][t][:5],
                                     changed_deck=int(raw['snaps'][-1][-2]!=new['snaps'][-1][-2])))
        out.append(dump(Z/'revised'/f'{p:04}.json.gz',data) if any_patch else r)
    print(hold[:2],len(hold),updates,flush=True)
    table('amendment.csv',updates)
    table('uncertain.csv',[dict(group=i,step=t,donor=u,original=s) for i,t,u,s in hold])
    print(dump(Z/'pool.json',dict(parts=out,initial=pin(Z/'main.json'),lock=base['lock'],audit=pin(Z/'main-test.json'),
          pricing=pin(Z/'pricing.json'),hold=hold,updates=updates,rechecked=actions)))
if __name__=='__main__':main()
