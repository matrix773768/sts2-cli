"""Secondary dose after the N8 interaction result. Hold the six blind tables fixed."""
from rp_batch8 import *
from metrics8 import key,pair_grid,MODELS
from statistics import fmean

DEEP=DES/'pairs32.json.gz'

def freeze32():
    gate(1000000000)
    tasks=[dict(t,n=24,g='pair_more',tag='vital8/pair_more/'+t['id']) for t in fast(TEST)['units']['pair_held']]
    assert len(tasks)==6 and not (DATA/'pair_more').exists()
    assert fast(donefile('pair_held'))['complete'] and all(len(t['moves'])==16 for t in tasks)
    print(put5(DEEP,dict(time=now().isoformat(),selection=pin(LOCK),first=pin(donefile('pair_held')),tasks=tasks,
        reason='Post-hoc check after 15 same, 15 opposite and 24 tied in the two four-key halves.',
        rule='All held tables. Independent 12+12 on new streams, then old first 4 plus new first 12 vs other halves. No tuning.')))

def read32(obs,locked,db):
    lookup={('pair_held',*key(x['t'])):x for x in locked if x['t']['g']=='pair_held'}
    small={key(x['t']):x for x in obs['pair_held']}
    out=[]
    for b in obs['pair_more']:
        t=b['t']
        prior=small[key(t)]
        assert t['moves']==prior['t']['moves']
        # Sort explicitly to retain the common condition key of each interaction.
        for count in (24,32):
            rows=[]
            for a in range(16):
                for j in range(2):
                    if count==32:
                        rows.extend(x for x in prior['rows'] if x['a']==a and x['k']//4==j)
                    rows.extend(x for x in b['rows'] if x['a']==a and x['k']//12==j)
            merged=dict(t=dict(t,n=count),rows=rows)
            out.extend(pair_grid('pair_held',merged,lookup,db))
    return out

if __name__=='__main__':freeze32()
