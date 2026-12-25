"""Direct scalar public audit. No use of fit labels in the replay reader."""
from nbase import *
LEVELS=(96,128,160,192,224,256,320,384,512,768,1024,1536,2048,2816)
def open_table():
    src=T/'student/stopping/D0';i=read(src/'fit.json')
    assert i['forest']==fh(src/'forest.gz') and i['script']==fh(src/'tree.rs')and i['spec']==fh(src/'spec.json')
    return read(src/'forest.gz')
def decide(tree,vector,price,cap,mode):
    agg=[0]*len(LEVELS)
    for branch in tree['roots']:
        while True:
            col,cut,less,more=tree['nodes'][branch]
            if col<0:
                v=tree['leaves'][cut]
                agg=[a+16*b-c*price for a,b,c in zip(agg,v[:14],v[14:],strict=True)];break
            branch=more if vector[col]>cut else less
    j=max([j for j,t in enumerate(LEVELS)if (128 if mode in [31,33] else 192)<=t<=cap],key=lambda j:agg[j])
    return LEVELS[j],agg
def public(pub,lines,reported):
    v=pub['board']
    enemies=[x for x in v['enemies'] if x['hp']>0]
    danger=sum(max(e['attack'][0],0)*e['attack'][1]for e in enemies if e.get('attack'))
    root=[len(pub['legal'])-int(pub['masked']is not None),len(enemies),len(v['hand']),v['energy'],danger,
          sum(e['hp']+e['block']for e in enemies),len(v['potions']),v['hp']]
    before=[y for y in lines if y[6]<=96]
    terms=[y for y in before if y[1]!='C']
    st=[y[3]for y in before if y[1]=='C']or [v['hp']]
    expected=root+[len(before),len(terms),sum(y[1]=='win'for y in terms),max(st)-min(st),max(st)-v['hp'],min(st)-v['hp']]
    assert reported==expected,(reported,expected)
def review(tag):
    path=T/'roots'/tag
    trial=read(path/'lock.json');tree=open_table()
    book=read(path/'done.gz')
    summary=defaultdict(Counter);prices=defaultdict(Counter);proof=[]
    for i in range(trial['size']):
        f=path/'items'/f'{i//128:04d}/{i}.gz';assert fh(f)==book['files'][str(i)][0]
        msg=read(f);arms=msg['data']
        if not arms:continue
        p=arms['P']
        for name,z in arms.items():
            cfg=trial['cfg'][name];m=cfg.get('night')
            if m not in (31,32,33,34,35,36):continue
            if m in (32,34)or m in(35,36)and cfg['nwork']>=192:
                assert [y[:2]for y in z['outcomes'][:len(p['outcomes'])]]==[y[:2]for y in p['outcomes']],(i,name)
                assert z['reveals'][:len(p['reveals'])]==p['reveals']
                prices[name]['prefix_verified']+=1
            if i>=trial['detail']or m>34:continue
            pth=path/'full'/f'{i}-{name}.gz';w=read(pth)['world']['search_log'][0]
            proof.append(fh(pth))
            a=w['nplan']['allocation']
            if a is None:
                assert z['stats']['steps']<=96
                summary[name]['closed']+=1;continue
            dose,price,x,net,cost=a
            assert cfg['nwork']==price and z['stats']['steps']<=dose<=cfg['cap']
            # Cross-check against P: do not use the adaptive arm's record of its
            # own first 96 choices, losses or timings.
            public(msg['pub'],p['outcomes'],x)
            amount,obj=decide(tree,x,price,cfg['cap'],m)
            assert dose==amount and obj==net
            summary[name][str(dose)]+=1
            prices[name].update(rows=1,ns=cost,actual=z['stats']['steps'])
    print(tag,dict(summary),dict(prices))
    put(path/'dose.json',dict(assignment=summary,runtimes=prices,digest=sig(proof),proof=fh(path/'done.gz'),
        model=sig(tree),reader=fh(Path(__file__))))
if __name__=='__main__':review(*sys.argv[1:])
