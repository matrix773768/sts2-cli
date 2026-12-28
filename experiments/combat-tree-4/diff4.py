"""Candidate-level differences (student minus teacher) and joint disagreement transitions."""
from match4 import *
def win(rows,col):return min(rows,key=lambda a:a[col])
def same(a):return tuple(a[1:5])
def score(z,j):
    h=z['h'];g=z['d'];n=h['init'];sa=z['normal'][j];d=sa['d'];q=sa['q']
    assert h['n']>1 and n==q['init']
    a=h['a'][:h['n']];b=q['a']
    pre=key(d['z'])!=key(g['z'])
    first=23+2*j
    assert all(same(v)==same(w)and w[8]==v[first]for v,w in zip(a[:n],b[:n],strict=True))
    assert key(win(a[:n],first))==key(d['z'])and key(win(a[:n],8))==key(g['z'])
    idx={same(v):v for v in b}
    for mode in ['initial','fixed','autonomous']:
        if mode=='initial':
            teacher=win(a[:n],9);student=win(a[:n],first+1)
            can=a[:n]
        elif mode=='fixed':teacher=h['z'];student=win(a,first+1);can=a
        else:teacher=h['z'];student=q['z'];can=[v for v in a if same(v)in idx]
        post=key(teacher)!=key(student)
        pairs=[((v[first]-v[8])/1e9,((idx[same(v)][9]if mode=='autonomous'else v[first+1])-v[9])/1e9,abs(v[9]-v[8])/1e9>=3) for v in can]
        yield mode,dict(pre=int(pre),post=int(post),fixed=int(pre and not post),created=int(not pre and post),kept=int(pre and post),
          flipped_teacher=int(key(teacher)!=key(g['z'])),flipped_student=int(key(student)!=key(d['z'])),
          same_slate=int([same(z)for z in a]==[same(z)for z in b]),widthE=len(a),widthS=len(b),pairs=pairs)
def run(label,method):
    rr=group(label)
    counts=defaultdict(list);byworld=[]
    for i,r in enumerate(rr):
        if method=='start':
            zz=[get(f'{label}-pre/{i}.gz')['z']]
        else:
            w=get(f'journey/{label}/{i}.gz')
            zz=[v for v in w['zz']if v is not None]
        for j,z in enumerate(zz):
            if z['h']['n']<2:continue
            for k,seed in enumerate(SEEDS):
                for name,a in [('J',k)]+([('M',k+2)]if method=='unique'else []):
                    for mode,row in score(z,a):
                        byworld.append(dict(world=i,root=j,seed=seed,model=name,stage=mode,**{k:v for k,v in row.items()if k!='pairs'}))
                        for s in [seed,'both']:counts[name,s,mode].append(row)
    save('score/'+label+method+'.gz',byworld)
    for (name,s,mode),v in counts.items():
        q=[x for t in v for x in t['pairs']]
        big=[x for x in q if x[2]]
        line=dict(group=label,panel=method,model=name,seed=s,mode=mode,roots=len(v),candidates=len(q),**{k:sum(t[k]for t in v)for k in v[0]if k!='pairs'})
        assert line['pre']-line['fixed']+line['created']==line['post']
        for i,k in enumerate(['before','after']):
            line[k+'_rate']=line['pre'if i==0 else 'post']/len(v)
            line[k+'_bias']=mean(t[i]for t in q)
            line[k+'_mae']=mean(abs(t[i])for t in q)
            line[k+'_large_mae']=mean(abs(t[i])for t in big)if big else None
            line[k+'_large_n']=len(big)
        if s=='both' and mode=='autonomous':print(line)
        yield line
def main(stage):
    modes=['start']if stage=='first'else ['unique']
    table('GAP-'+stage+'.csv',[row for name in ['test','weak']for panel in modes for row in run(name,panel)])
if __name__=='__main__':main(sys.argv[1])
