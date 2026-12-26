"""Read finite-HP events again, separately from the adapter and minimization."""
from batch5 import *
def account(tag):
    rows=[];summary=Counter()
    md=read(J/f'diff/{tag}.json')
    assert not md['bad']
    r=Probe('g3')
    for path in sorted((J/f'diff/{tag}').glob('*.gz')):
        z=read(path);t=z['result']
        if z['group'] not in ('Whirlwind','TwinStrike','real.11466','real.23442'):continue
        if not int(t['states'][0]['state'][124]):continue
        seq=r(**z['inp'],actions=t['tape'])
        assert len(seq)==len(t['tape'])+1
        b=seq[0]['board'];sk='RedSkull'in dict(b['relics']);life=b['hp'];maxhp=b['max_hp']
        total=0;rev=0;skull=0;alive=0
        for prev,step,post in zip(seq[:-1],t['states'],seq[1:],strict=True):
            assert prev['board']['hp']==life
            lost=0
            for a,d in post['paid']:
                assert life==a
                if d>a and a>0:
                    assert 'board'not in post and d==min(maxhp,a+6)==post['settled']
                    continue
                if d>a:
                    assert life==0 and not sk and not rev and d==max(1,maxhp*3//10)
                    assert 'FairyInABottle'in prev['board']['potions']
                    rev+=1
                if sk and a>maxhp//2>=d>0:skull+=1
                lost+=max(0,a-d)
                life=d
            if 'board'in post:
                player=post['board']
                assert life==player['hp']
                if sk:assert dict(player['powers']).get('Strength',0)==3*int(2*life<=maxhp)
                if rev:
                    assert not player['potions']
                    alive+=1
            else:assert post['settled']==(min(life+6,maxhp)if life else 0)
            assert lost==step['price']
            total+=lost
        assert total==t['loss'] and (life==0)==bool(t['dead'])
        rows.append(dict(trial=z['id'],group=z['group'],red=int(sk),threshold=skull,revive=rev,
            after=alive,dead=t['dead'],loss=total,acts=len(seq)-1))
        summary.update({k:rows[-1][k]for k in ['red','threshold','revive','after','dead','acts']})
    r.close()
    assert summary['revive'] and summary['threshold']
    print(len(rows),summary,now(),flush=True)
    store(f'vital/{tag}.json',dict(at=now(),rows=rows,counts=summary))
if __name__=='__main__':account(sys.argv[1])
