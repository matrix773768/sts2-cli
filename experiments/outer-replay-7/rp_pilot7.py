"""Each cell has two fresh keys at two HPs, plus gate comparisons. No pilot outcomes enter training."""
from rp_query7 import *
from itertools import product

def contexts():
    order=read(PLAN)['order']['engineering']
    rows={}
    for seed in order+[1926197246]:
        if seed==1926197246:
            ref=read(SIXTH/'design/checked/1926197246.json.gz')['problem']['ref']
        else:
            ref=read(SOURCE/'engineering'/f'{seed}.json')['file']
        w=recover(ref)['world']
        for a in [1,2,3]:
            menus=menu_windows(w,a)
            if len(menus)<2:
                continue
            r,m=menus[0]
            reg=region(r['ov_pre'])
            if reg in rows:
                continue
            def mk(row,ms=()):
                return source(seed,'engineering',ref,w,row,ms)
            base=next(t for t in w['rows'] if t['ov_pre']['act']==a and t['ov_pre']['phase']=='MapChoice')
            rows[reg]=(mk(base),mk(r,[m]),mk(r,[m,menus[1][1]]))
    assert rows.keys()==ALL.keys()
    for reg,us in rows.items():
        for u in us:
            reason=qualify(u)
            assert not reason,(reason,reg)
        print(reg,[x['seed'] for x in us],flush=True)
    return rows

def design():
    gate(300000000)
    target=ENG/'sources.json.gz'
    if target.exists():
        return read(target)
    rows=contexts()
    for reg,(base,u,v) in rows.items():
        e=ALL[reg][0]
        for i in range(4):
            q,_=makeq(u,[i],e,'full','legal',0)
            launch=preview(u['seed'],q)
            bind(u,[i],launch,q)
            natural=dict(q,prefix=q['prefix']+[i])
            natural.pop('rp6')
            r=preview(u['seed'],natural)
            for k in ['entered','initial','rp7']:
                assert r[k]==launch[k],(reg,k)
        q,_=makeq(v,[1,3],e,'full','legal',1)
        x=deepcopy(q['rp6'])
        x['items'][0]['pick']=4
        bad=[dict(hp=0),dict(hp=v['start']['max']+1),dict(enc=ALL['Hive' if reg!='Hive' else 'Glory'][0]),
             dict(act7=6),dict(rp7='real'),dict(rp6=x),dict(rp6=dict(q['rp6'],items=q['rp6']['items'][::-1]))]
        rejected=[preview(v['seed'],q|item).get('rejected') for item in bad]
        assert all(rejected),rejected
        base['negatives']=rejected
    print(put5(target,rows))
    return rows

def cell(arg):
    reg,i=arg
    e=ALL[reg][i]
    gate(400000000)
    t=ENG/f'{e}.json.gz'
    if t.exists():
        return read(t)['summary']
    base,u,v=read(ENG/'sources.json.gz')[reg]
    tic=perf_counter()
    data=[]
    for hp in ('full',max(1,u['start']['max']//2)):
        for k in range(2):
            r=fight(u,[k],e,hp,'qualify',k)
            data.append(r)
    summary=dict(reg=reg,e=e,n=len(data),cpu=sum(r['play']+r['verify'] for r in data),
        verify=sum(r['verify'] for r in data),seconds=perf_counter()-tic,
        wins=sum(r['label']['won'] for r in data),roster=data[0]['proof']['entry']['rp7']['roster'])
    # Control 1: resolve a real card directly, then use the non-draft query at the same key.
    q,a=makeq(u,[0],e,'full','qualify',0)
    q.pop('rp6')
    q['prefix']=q['prefix']+[0]
    actual=run(worker(),u,q,a)
    aa=data[0]['proof']
    bb=actual['proof']
    for key in ['initial','entered','rp7','source']:
        assert aa['entry'][key]==bb['entry'][key],(e,key)
    for key in ['actions','after','fight']:
        assert aa[key]==bb[key],(e,key)
    # Control 2: the old entry only accepted locally observed map bosses.
    old=None
    if i<3 or base['start']['boss']==e or (base['act']==3 and i>=3):
        q,a=makeq(base,[],e,'actual','compat',0,strip=False)
        legacy={k:q[k] for k in ('act2_standard','rp_glory','enc','key','prefix','hp')}
        if base['act']==3 and i>=3:
            legacy.update(rp5_no_manual=False,rp5_single=True)
        past=preview(base['seed'],legacy)
        if 'rejected' not in past:
            new=run(worker(),base,q,a)
            raw=run(worker('stage6a'),base,legacy,a,True)
            for k in ('source','entered','initial','room','encounter'):
                assert raw['proof']['entry'][k]==new['proof']['entry'][k],(e,k)
            for k in ('actions','after','fight'):
                assert raw['proof'][k]==new['proof'][k],(e,k)
            old=dict(raw=raw,new=new)
    summary['legacy']=old is not None
    aba=[]
    if i==1:
        for s in ([0,0],[3,1],[0,0]):
            aba.append(fight(v,s,e,'full','aba',0))
        for k in ('entry','actions','after','fight'):
            assert aba[0]['proof'][k]==aba[2]['proof'][k]
        assert aba[0]['label']['entry']!=aba[1]['label']['entry']
    put5(t,dict(data=data,actual=actual,old=old,aba=aba,summary=summary))
    return summary

def execute(n,targets):
    design()
    panel=list(product(ALL,range(6)))
    if targets:
        panel=[(reg,i) for reg,i in panel if reg+'-'+str(i) in targets]
    with ProcessPoolExecutor(n) as pool:
        for t in pool.map(cell,panel):
            print(t['e'],t['n'],round(t['cpu'],2),t['legacy'],t['roster'],flush=True)

if __name__=='__main__':
    execute(int(sys.argv[1]),sys.argv[2:])
