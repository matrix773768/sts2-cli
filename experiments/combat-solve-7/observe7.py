"""Attribute observed effects with native public deltas and completed steps only."""
from lock7 import *
from read_ss import native
def show(b):
    if not b:return None
    return dict(hp=b['hp'],enemy=[e['hp']for e in b['enemies']],powers=b['powers'],block=b['block'],energy=b['energy'],hand=[c['kind']+'+'*c['level']for c in b['hand']],pots=b['potions'])
def trace(r,x,lab):
    case=r['case'];z=read(Z/f'final/b1/{case}.gz')['D'];cold=read(Z/f'cold/b1/{case}.gz')
    seq,ref=native(lab,r,x,z,'D')
    assert ref==cold['refs']['D']
    rows=[];counts=Counter()
    for j,(f,nf,step)in enumerate(zip(seq[:-1],seq[1:],z['states'],strict=True)):
        b=f['board'];nb=nf.get('board');old=show(b);new=show(nb)
        who=dict(b['powers']);after=dict(nb['powers'])if nb else {}
        s=tuple(map(int,step['state']));a=step['action'];hits=[];play='';options=[];kind=''
        meter=cold['witness'][j][1];det=step['detail']
        if ppdrink(s,a):
            options=[c[0]for c in nb['choice']['options']]
            assert pids(nb)==list(map(int,z['states'][j+1]['state'][139:142]))
        if det.startswith('PlayCard'):
            c=b['hand'][int(re.findall(r'\d+',det)[0])]
            kind=c['kind']
            if kind in powers7():
                assert meter[10]>0
                play=kind
        if meter[11]and 'Juggernaut'in who:
            assert step['label'].startswith(('Defend','Strike'))
            if new:assert sum(old['enemy'])-sum(new['enemy'])>=who['Juggernaut']
            hits.append('JuggernautCard')
        if meter[12]and 'Unmovable'in who:
            assert kind=='DefendIronclad'
            if new:assert new['block']-old['block']>=10
            hits.append('Unmovable')
        if a==0:
            if 'Aggression'in who and new and len(new['hand'])==6 and new['hand'][0].endswith('+'):hits.append('AggressionCard')
            if 'Inferno'in who and new and new['hp']<old['hp'] and sum(old['enemy'])>sum(new['enemy']):hits.append('InfernoCard')
            if 'Hellraiser'in who and (not nb or sum(old['enemy'])>sum(new['enemy'])):hits.append('HellraiserCard')
            if 'Stampede'in who and any(i[0]==j for i in cold['forced']):hits.append('StampedeCard')
            if 'DemonForm'in who and after.get('Strength',0)>who.get('Strength',0):hits.append('DemonFormCard')
            if 'Pyre'in who and new and new['energy']>3:hits.append('Pyre')
            if meter[13] and 'DarkEmbrace'in who and new and len(new['hand'])>5:hits.append('DarkEmbraceCard')
        counts.update(hits)
        rows.append(dict(j=j,kind=kind,installed=play,hits=hits,options=options,pre=old,post=new,act=a,paid=step['price']))
    return dict(case=case,counts=counts,steps=rows,receipt=ref['receipt'])
def run():
    locked();sub=chosen7();data=actual(sub);bind7();lab=Host()
    try:v=[trace(r,data[r['entry']],lab)for r in sub]
    finally:lab.close()
    print([(w['case'],w['counts'])for w in v if w['counts']])
    save('observed.gz',v)
if __name__=='__main__':run()
