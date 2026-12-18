from inference1 import *
def main():
    safe(True);p=Z/'main';v=obj(p/'rechecked.json.gz')
    assert v['arena']==pin(p/'arena.json') and v['worlds']==pin(p/'natural.json.gz')
    solo=v['solo'];supply=read(L/'supply.json')
    assert supply['confirmed']==sig(load(read(p/'test.json')['slate']))
    assert [t['raw'] for t in solo]==read(p/'arena.json')['raw']
    assert len(solo)==supply['selected']*2
    ids=sorted({row['key'][0] for row in solo})
    matrix=[];issues=[];coverage=Counter()
    for r in solo:
        s,g=r['key']
        if r['issues']:issues.append(dict(origin=ids.index(s),room=g,problems=r['issues'],raw=r['raw']))
        for x in r['answers']:
            assert s==x['seed'] and g==x['room']
            matrix.append(dict(origin=ids.index(s),**{k:v for k,v in x.items() if k not in ('seed','root','offered','played','used')}))
            coverage.update({k:x[k] for k in ('det','inner','C','applied')})
    table('solo.csv',matrix)
    pairs=[];summary={}
    for left,right in ('EG','EW','GN','NW','GW','EN'):
        v1,rows=compare(solo,left,right);pairs.extend(rows);summary[left+'-'+right]=v1
    all10,common=compare(solo,'E','G',True)
    pairs.extend(common);table('intervals.csv',pairs)
    totals,tags,levels=behavior(solo)
    table('behavior.csv',totals);table('routes.csv',tags);table('strata.csv',levels)
    whole,worlds=journeys(v['natural']);order=sorted(x['seed'] for x in v['natural'])
    table('journeys.csv',[dict(origin=order.index(x['seed']),**{k:v for k,v in x.items() if k!='seed'}) for x in worlds])
    matches=[r['seed'] for r in v['natural'] if 'issue' in r]
    assert not set(ids)&set(order)
    rt=read(p/'reverse.json');assert rt['count']==80 and rt['base']==pin(p/'arena.json')
    scores=dict(primary='E-G',comparisons=summary,all10=all10,issues=issues,origins=len(ids),solo=len(matrix),coverage=coverage,
          natural=whole,world_errors=matches,source=pin(p/'rechecked.json.gz'),reverse=pin(p/'reverse.json'))
    emit('scores.json',scores)
    print(summary['E-G'],whole['arms'],flush=True)
if __name__=='__main__':main()
