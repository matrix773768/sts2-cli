"""Account for all submitted, packed and evaluated rows, and decisions at shared prefixes."""
from effects13 import *
def outreach():
    totals=defaultdict(Counter);hits=Counter();div=[];visits=defaultdict(list)
    for i,(r,b) in enumerate(read(OLD/'panel-hard.gz')):
        d=load('whole',i);logs={};tapes={}
        for name in A:
            z=d[name];ids=[];ct=totals[name];used=set()
            logs[name]={};w=z['result']['world'];tapes[name]=w['tape']
            for l in w['search_log']:
                f=l['f6'];step=l['step']
                logs[name][step]=f
                assert w['tape'][step:step+len(f['commit'])]==f['commit']
                ct['roots']+=1
                if 'result7'not in f:continue
                for chunk in f['result7']['steps']:
                    ct['trials']+=1
                    src=chunk.get('source',[])
                    assert len(src)==chunk['cCount']
                    ct['visits']+=len(src)
                    if src:
                        ct['prior']+=sum(tag=='C' for tag,_ in src)
                        ids.append((step,chunk))
            if name=='Plan':continue
            for (step,chunk),item in zip(ids,z['prices'],strict=True):
                dep,keys,prices,proof,fresh,active=item
                vals=[v['score'] for col in chunk['evidence']for v in col if not v.get('error')and v['hp']is None]
                assert dep==chunk['job']['depth'] and all(kind=='new'for kind,k in chunk['source'])
                assert all(abs(prices[u]-v)<1e-9 for (_,u),v in zip(chunk['source'],vals,strict=True))
                assert len(set(keys)-used)==fresh
                used.update(keys)
                ct['batch']+=1;ct['unique']+=fresh;ct['eligible']+=active;ct['packed']+=len(keys)
                visits[name].append(len(vals))
                assert (proof is not None)==(fresh>0 and name=='H16')
            assert len(used)==z['times'].get('fresh',0)
            for k,v in z['times'].items():
                if k.startswith('law/'):ct[k]+=v
        for a,c in PAIRS:
            k=a+'-'+c;first=True
            for step in sorted(set(logs[a])&set(logs[c])):
                if tapes[a][:step]!=tapes[c][:step]:break
                v,u=logs[a][step],logs[c][step]
                assert v.get('offer',{}).get('words')==u.get('offer',{}).get('words')
                hits[k+'/matched']+=1
                if v['commit']!=u['commit']:
                    hits[k+'/word']+=1
                    if first:
                        div.append(dict(i=i,c=r['cell'],enc=b['enc'],pair=k,step=step,
                            hp=[d[n]['result']['world']['settled'][0]['hp']for n in (a,c)],
                            commits=[v['commit'],u['commit']],picks=[v['pick'],u['pick']],
                            decisions=[f['result7']for f in (v,u)]))
                        first=False
                if 'result7' in v and 'result7' in u:
                    s,t=v['result7'],u['result7']
                    hits[k+'/focus']+=s.get('focus')!=t.get('focus')
                    hits[k+'/shallow']+=s.get('initial')!=t.get('initial')
                    hits[k+'/provisional']+=s.get('base')!=t.get('base')
    print(hits)
    for n,ct in totals.items():print(n,{k:v for k,v in ct.items() if '/'not in k})
    print([(d['i'],d['hp'])for d in div if d['pair']=='H16-H0'])
    save(W/'checked/reach.gz',dict(accounting=totals,matched=hits,first=div,visits={k:band(v)for k,v in visits.items()}))
