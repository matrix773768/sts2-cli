"""Recompute post hoc route and score tables without the analysis modules.
The 316 IDs are bound to the original independent match proof. Reopen their raw files.
No runs or writing, including on an already sealed checkout.
"""
from nbase import *
import csv
def read_csv(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig') as src:return list(csv.DictReader(src))
def selected(items):
    if items['chosen'] is None:return None
    x=items['outcomes'][items['chosen']]
    return x[0],x[1]
def check():
    h=read(D/'SUFFIX.json')
    assert h['code']==fh(H/'value_trace.py')
    assert all(fh(D/(name+'.csv'))==v for name,v in h['tables'].items())
    p=T/'roots/late';s=read(p/'main/second.gz')
    assert fh(p/'main/second.gz')==h['source']
    assert s['rows']==fh(p/'main/roots.gz')and s['proof']==fh(p/'done.gz')
    wanted={r['id']for r in read(p/'main/roots.gz')['W']if r['exclusive']}
    assert len(wanted)==316
    files=read(p/'done.gz')['files']
    counters=defaultdict(Counter)
    widths=['N256m29','N768m29','N2048m29','N2304m29','N2560m29','N2816m28']
    f,m,j=widths[0],'N256m36b96','N384m10'
    for row in read_csv('SUFFIX-DETAIL'):
        i=int(row['root']);wanted.remove(i)
        path=p/'items'/f'{i//128:04d}'/(str(i)+'.gz')
        assert fh(path)==files[str(i)][0]
        original=read(path);entry=original['data']
        assert original['id']==i and {r['position']for r in entry.values()}=={sig(original['pub'])}
        target=selected(entry['W'])
        menus={a:[(t[0],t[1])for t in r['outcomes']]for a,r in entry.items()}
        assert target and target not in menus['P']
        first=next(k for k in widths if target in menus[k])
        assert all(target in menus[k] for k in widths[widths.index(first):])
        assert row['band']==first and row['kind']==target[1]and int(row['later_gap'])==0
        for name,k in [('m1',m),('fifo',f),('joint',j)]:
            assert int(row[name])==int(target in menus[k])
        assert int(row['deployed'])==int(target==selected(entry[m]))
        steps=target[0]
        length=max(b for b in range(len(steps)+1)if not b or any(t[:b]==steps[:b]for t,_ in menus[m]))
        assert (length,len(steps))==(int(row['common']),int(row['length']))
        legal=[z for z in entry['W']['outcomes'] if z[1]=='C'and z[2]is not None]
        high=max((z[2]for z in legal),default=0)
        for arm,key in [(m,'near'),(f,'fifo_near'),('P','original_near'),('N2048m29','lookahead')]:
            assert int(row[key])==any(z[2]+.5>=high and (z[0],z[1])in menus[arm]for z in legal)
        hit=int(row['m1']);c=target[1]=='C'
        groups=['all','band/'+first,'net/'+str(hit),'tier/'+target[1],
             'overlap/'+''.join(row[t]for t in ['fifo','m1','joint'])]
        if not hit:groups.append('miss/'+target[1])
        if target not in menus[widths[2]]:groups.append('unreached2048')
        for group in groups:
            counters[group].update(roots=1,m1=hit,deployed=int(row['deployed']),joint=int(row['joint']),
             fifo=int(row['fifo']),remaining_three_or_more=int(len(steps)-length>=3),
             c=int(c),c_near=int(c)*int(row['near']),c_2048=int(c)*int(row['lookahead']))
    assert not wanted
    summary=read_csv('SUFFIX-SUMMARY')
    for r in summary:
        sub=counters.pop(r['group'])
        assert all(int(r[k])==v for k,v in sub.items())
    assert not counters
    origin=read(D/'FIRST-DIVERGENCE.json');a=T/'fixed/f5'
    assert h['switches']==fh(D/'FIRST-DIVERGENCE.json')
    assert origin['details']==fh(a/'switches.gz') and origin['matrix']==fh(a/'matrix.gz')
    source=read(a/'switches.gz');matrix={(x['rank'],x['arm']):x for x in read(a/'matrix.gz')}
    seen=defaultdict(Counter)
    for z in source:
        i=z['rank'];x=z['base'];y=z['test']
        left=matrix[i,x];right=matrix[i,y]
        assert left['tape']!=right['tape']and left['entry']==right['entry']
        a1=left['loss']-right['loss']
        assert z['hp']==a1
        groups=['all']
        if z['test_kind']==z['base_kind']=='C':
            u=z['test_score'];v=z['base_score']
            tag='over' if u>v+.5 else ('under'if v>u+.5 else 'near')
            f=z['base_end'];t=z['test_end']
            groups+=['C','hp/'+('more'if t>f else 'less'if t<f else'equal'),'diff/'+tag,
                'phase/'+z['cell'].split('.')[0]+'/'+tag,'tag/'+z['tag']+'/'+tag]
        else:groups.append('other')
        for k in groups:
            seen[x,y,k].update(n=1,hp=a1,better=int(a1>0),worse=int(a1<0),rescue=int(left['win']<right['win']),
                loss=int(left['win']>right['win']),potion=left['drink']-right['drink'])
    rows=read_csv('SCORE-DELTA')
    for r in rows:
        q=seen.pop((r['base'],r['test'],r['group']))
        assert all(int(r[k])==v for k,v in q.items())
    assert not seen
    print('raw root comparison',316,'groups',len(summary),'fixed pairs',len(source),'score groups',len(rows))
if __name__=='__main__':check()
