"""Count later training observations once, regardless of the number of earlier activations."""
from rp_tables import *
from rp_check import rows
def main():
    safe();post=[];coverage=[];counts=Counter();stages=Counter();enclosing=Counter()
    index=read(Z/'chain.json')['index']
    for b in csvfile('battles.csv'):
        battle=b['battle'];ref=index[battle];x=fast(ref['ref'])['active'][str(ref['j'])]
        start=int(b['step'])
        gain=[]
        for t,entries in x['events']:
            active=False
            for ex in entries:
                if ex.startswith('begin:'):active=int(ex.split(':')[4])>0
                if ex.startswith('end:'):active=False
                if active and ex.startswith('gain:'):gain.append(start+t)
        proof=[start+int(r['step']) for r in csvfile('triggers.csv') if r['battle']==battle and int(r['loss'])>0]
        assert gain==proof
        label='not_both_legal' if b['both_legal']=='False' else 'legal_not_both' if b['both_used']=='False' else 'both_used'
        coverage.append(dict(id=b['id'],battle=battle,group=label,A=int(b['A_play']=='True'),B=int(b['B_play']=='True'),
                same=int(b['same_step']=='True'),fit=int(b['current_cost_fits']=='True'),gain=int(bool(gain)),order=b['first']))
        c=[i for i,_ in x['meta']['cs']];counts['coheld_C']+=len(c)
        assert (bool(gain) and max(c)>min(gain))==(b['later_C']=='True')
        if gain:
            counts['gain_C']+=len(c)
            for t in c:
                if t>min(gain):
                    post.append(dict(id=b['id'],battle=battle,t=t,first=min(gain),prior=sum(q<t for q in gain),room=b['room']))
    assert len({v['battle'] for v in post})==36 and len({v['id'] for v in post})==33
    outcome=Counter()
    for w in rows('worlds.csv.gz'):
        if w['fate']=='unresolved':continue
        if w['order']:outcome['completed']+=1
        elif w['A_ever']=='0' and w['B_ever']=='0':outcome['never_either']+=1
        elif w['fate']=='held_then_declined':outcome['legal_while_held']+=1
        else:outcome['gain_no_legal_while_held']+=1
    assert sum(outcome.values())==57595
    table('later_C.csv',post)
    table('use.csv',grouped(coverage,['group','A','B','order'],['same','fit','gain']))
    print(counts,len(post),outcome,flush=True)
    emit('yield.json',dict(**counts,post=len(post),fates=outcome))
if __name__=='__main__':main()
