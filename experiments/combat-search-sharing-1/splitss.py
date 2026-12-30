"""Post hoc decomposition of the existing 48-column continuation panel.
All bins are descriptive. No stratum is used as a policy selector."""
from sumss import output, DOC, fmt
import csv, math
def table(name):
    return list(csv.DictReader((DOC/(name+'.csv')).read_text('utf8').splitlines()))
def run():
    diff={(q['key'],q['a'],q['b']):q for q in table('HC_DETAIL')}
    a,b,c,d='hf@2@1','hf@12@1','hf@2@2','hf@12@2'
    rows=[]
    for q in table('DECISIONS'):
        k=q['key']
        def amt(x,y,col='du'):
            return float(diff.get((k,x,y),{}).get(col,0))
        p,z=amt(a,b),amt(c,d)
        u,v=-amt(c,a),amt(b,d)
        assert abs(p+v-u-z)<2.1e-6
        old,new,end0,end1=[int(q[h])for h in ('old','new','old12','new12')]
        pre=old!=new
        post=end0!=end1
        assert pre==((k,a,b)in diff) and post==((k,c,d)in diff)
        assert post==(q['old_move']!=q['new_move'])
        kind=('unchanged'if not pre else 'removed')if not post else (
            'created'if not pre else 'preserved'if (old,new)==(end0,end1)else 'revised')
        gap=abs(float(q['base_delta'])-float(q['adj_delta']))
        rows.append(dict(key=k,donor=q['donor'],kind=kind,pre=p,post=z,sameReview=u,shareReview=v,
            preDiff=int(pre),postDiff=int(post),rescue=amt(c,d,'rescue'),lost=amt(c,d,'lost'),
            magnitude=gap,book=amt(c,d,'book'),swing='0-3'if gap<=3 else '3-9'if gap<=9 else '>9',
            prefix='same' if q['old_move'].split()[0]==q['new_move'].split()[0]else 'other',
            exposure='gt99' if float(q['unresolved'])>.99 else 'le99'))
    assert len(rows)==519
    data=[]
    for name in ['kind','prefix','swing','exposure']:
        active=rows if name=='kind'else [r for r in rows if r['postDiff']]
        for value in sorted(set(q[name]for q in active)):
            x=[r for r in active if r[name]==value]
            s=dict(group=name,item=value,n=len(x),donors=len(set(q['donor']for q in x)))
            for col in ('pre','post'):
                for sign in (-1,0,1):s[col+['Tie','Good','Bad'][sign]]=sum((1 if r[col]>0 else -1 if r[col]<0 else 0)==sign for r in x)
            for col in ('rescue','lost','preDiff','postDiff'):s[col]=int(sum(r[col]for r in x))
            for col in ('pre','post','sameReview','shareReview','magnitude','book'):
                s[col]=fmt(sum(r[col]for r in x)/len(x),6)
            s['contribution']=fmt(sum(r['post']for r in x)/len(rows),6)
            data.append(s)
            print(name,value,s['n'],s['pre'],s['post'],s['contribution'],s['rescue'],s['lost'])
    output('SPLIT',data)
if __name__=='__main__':run()
