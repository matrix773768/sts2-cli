"""Secondary review only. Explain routing at the public quote boundary."""
from equiv import root
from machine2 import *
from collections import Counter
def reason(key,rec):
    if key[0]not in (0,4,7,19):return 'enemy'
    if key[1]>16:return 'razor'
    h,b,d,*x=map(int,rec['state'])
    if any(v and i not in (*range(25),27,32,35,42,43,53,54,55,56,143)for i,v in enumerate(x)):return 'flags'
    cards=[key[3+6*j:9+6*j] for j in range(key[1])]
    pure=set()
    for j,(k,up,e,damage,block,target)in enumerate(cards):
        if k in (0,1,4,5,12)and e>0:pure.add(j)
        elif k not in (2,3,6,7,10,19,28,77,78):return 'kind'
    if x[24]or x[27]:return 'choice'
    if x[18]<2:return 'energy'
    opts=0;bound=[0,0]
    for a in rec['menu']:
        if not 1<=a<=64:continue
        k,j=divmod(a-1,4)
        if k not in pure:continue
        opts+=1;name,up,e,hit,*rest=cards[k]
        if hit:
            if j>=2:return 'target'
            unit=(hit+x[17])*(3 if x[6+j]else 2)//2
            bound[j]+=unit*min((h>>(8*k))&255,x[18]//e)*(2 if name==12 else 1)
            if bound[j]>=x[j]:return 'kill_possible'
    return 'eligible'if opts>=2 else 'few_classes'
def main():
    f=unlock();examples=[]
    lab=Probe('g3');w=Unit('w');c=Unit('fast');proof=Unit('proof');oracle=Unit('oracle')
    try:
        for s in (973959,985955):
            examples.append(root(lab,w,c,req(s,0,0)))
        save('qa/tails.gz',examples)
        new=[];totals={}
        def count(tag,trial):
            item=trial['runs']['c']['row'];cnt=totals.setdefault(tag,Counter())
            for st in item['states']:
                if st['quote']:
                    k=reason(item['key'],st)
                    cnt[k]+=1
                    if k=='eligible':assert st['quote'][-1]['account'][6]>0
        for path in verified('cross')['files']:
            for row in read(Z2/path):
                count('group'+str(row['group']),row)
                if row['idx']%32>=4:continue
                fr,=lab(**row['inp'])
                a=quote(oracle,fr,2,5000000,300000)
                b=quote(proof,fr,2,5000000,300000)
                assert signature(a['answer'])==signature(b['answer'])and 'act'in a['answer']
                new.append(dict(idx=row['idx'],g=row['group'],a=a,b=b,counters=proof.last()))
        assert len(new)==16
        for path in verified('transfer')['files']:
            for row in read(Z2/path):
                if row['runs']:count('panel',row)
        for j in range(480):
            for item in read(Z2/f'war/main/{j:04}.gz')['items']:count('war'+str(item['cell']),item)
        save('qa/routes.gz',dict(recheck=new,totals=totals))
        print(totals)
        for r in examples:print(r['inp'],r['orig'],r['left'],r['unique'],r['frame']['menu'],r['chosen']['act'])
    finally:
        for q in (lab,w,c,proof,oracle):q.close()
if __name__=='__main__':main()
