"""Rule-level spot checks. No conservation assumption through generated-card events."""
from lab10 import *
def cards(board):
    c=Counter()
    for zone in ('hand','discard','play','exhaust','top','bottom'):
        for card in board[zone]:c[card['kind'],card['level']]+=1
    for card,n in board['bag']:c[card['kind'],card['level']]+=n
    return c
def main():
    import orjson
    sample=orjson.loads(gzip.decompress((W/'sample0.gz').read_bytes()))
    checks=[('w1801Elite_0',0,'deterministic'),('w1391Elite_11',3,'random draw and shuffle'),
         ('w1661Elite_0',0,'put back'),('w1051Elite_10',3,'potion choice')]
    meta={r['root']:r for r in get(W/'fixed.gz')}
    tr=[]
    for k,a,test in checks:
        row=next(v for v in sample if v['root']==k and v['a']==a)
        word=meta[k]['words'][a];f=row['frames'][:len(word)+1]
        invoice=next(t for t in get(W/'rechecked/fixed.gz')if t[:3]==[k,a,0])
        assert all(x['index']==ix and b['detail'][ix]==action for x,b,ix,action in zip(f[1:],f,word,row['actions']))
        assert sum(max(0,u-v)for x in f[1:]for u,v in x['paid'])==invoice[3]
        s,f0=f[0]['board'],f[-1]['board']
        assert sig(s)==meta[k]['base']and all(cards(t['board'])==cards(s) for t in f)
        assert len(s['potions'])-len(f0['potions'])==sum('DrinkPotion' in a for a in row['actions'][:len(word)])
        if test=='put back':
            assert f[4]['board']['choice']['kind']=='PutBack'and f[5]['board']['top'][0]['kind']==f0['hand'][0]['kind']=='Bully'
        if test.startswith('random'):assert len(f0['hand'])>len(f[-2]['board']['hand']) and len(f0['discard'])<len(s['discard'])
        if test.startswith('potion'):
            assert f0['choice']['kind']=='AddGeneratedFreeToHand'
            assert sum(cards(row['frames'][len(f)]['board']).values())==sum(cards(s).values())+1
        tr.append(dict(root=k,a=a,test=test,cards=sum(cards(s).values()),steps=len(word),paid=invoice[3],
            start=s['hp'],after=f0['hp'],later=invoice[4],settled=invoice[5],actions=' / '.join(row['actions'][:len(word)])))
    table('INVENTORY',tr);print('audited',len(tr))
if __name__=='__main__':main()
