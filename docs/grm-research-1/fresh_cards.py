"""A small prospective, two-binary transfer check in the published GRM-4 single-action fixture."""
from card_fit import *
OUT=D/'native'
LISTS={
    'change':'DemonicShield Scare Mirage Hotfix Chill Graveblast Fusion Ignition',
    'negative':'StrikeIronclad Bash DefendIronclad DefendSilent ShrugItOff Uppercut LegSweep Slice',
    'exhaust':'Shiv MoltenFist Feed Impervious Assassinate TheHunt',
    'dual':'IronWave Dash'}
def native(i,mode,commands=()):
    f=ROOT4/f'trace{i}.exe'
    assert fh(f)==M4['external'][f.name][1]==js(S4/'engines.json')[i]['hash']
    assert mode in ('catalog','single','meta')
    inp=''.join(' '.join(map(str,x))+'\n'for x in commands).encode()
    proc=subprocess.run([f,mode],input=inp,capture_output=True,creationflags=0x08000000,timeout=90,cwd=X/'tmp')
    if proc.returncode:
        return dict(unresolved=proc.returncode,error=proc.stderr[:320].decode('utf8','replace'))
    return [json.loads(v) for v in proc.stdout.splitlines()] if commands else json.loads(proc.stdout)
def forecast():
    check4=[native(i,'catalog')for i in (0,1)]
    assert check4[0]==check4[1] and len(check4[0])==720
    cat={a['id']:a for a in check4[0]}
    z=unpack(D/'cards/share.gz')
    specs={r['mode']:(r['use'],r['gate'])for r in z if r['ep']==1 and r['fold']==3 and r['seed']==50111 and r['n']==128 and r['mode']in ('single','matched')}
    old={row['actor']for row in csv.DictReader((S4/'tables/syntax.csv').open(encoding='utf-8-sig'))}
    cases={};serial=0
    for subtype,listing in LISTS.items():
        for name in listing.split():
            c=cat[name];assert c['on'] and name not in old
            assert all(f['actual']==name and f['up']==bool(j) for j,f in enumerate(c['forms']))
            assert subtype not in ('change','negative','exhaust')or [int(f['exhaust'])for f in c['forms']]=={'change':[1,0],'negative':[0,0],'exhaust':[1,1]}[subtype]
            rng=np.random.default_rng(190641+serial)
            batch=[];rows=[]
            for i in range(64):
                up=i%2;f=c['forms'][up]
                seed=14021800+serial*500+i
                hp=int(rng.integers(2,81));shield=int(rng.integers(0,16));pre=int(rng.integers(0,14));level=int(rng.integers(2,6))
                for on in (0,1):
                    a=f['attack'];hits=int(a>0)
                    cmd=[seed,int(c['role']=='Silent'),73,pre,7,hp,shield,0,0,level*on,0,1,2,8,c['idx']*2+up]
                    batch.append(cmd)
                    rows.append([a,hits,f['block'],int(f['exhaust']),0,0,level*on,0,shield,hp])
            y=np.array(rows,dtype=np.int32).reshape(1,64,2,10)
            pred={k:replay_card(y,1,*v).reshape(-1).tolist()for k,v in specs.items()}
            cases[name]=dict(part=subtype,commands=batch,public=rows,forms=[{k:f[k]for k in ('block','attack','exhaust','kind','up')}for f in c['forms']],pred=pred)
            serial+=1
    assert serial==24
    h=put(OUT/'forecast.gz',cases)
    v=dict(time=now(),engines=[fh(ROOT4/f'trace{i}.exe') for i in (0,1)],source=fh(S4/'micro4.rs'),g4=PIN4,catalog=sha(raw(check4[0])),inputs=fh(D/'cards/share.gz'),total=serial*64,code={k:fh(k)for k in ('fresh_cards.py','card_fit.py','cards.py','card_share.py')},learned=specs,forecast=h,question='paired net block; 64 new environment roots per card; technical unknown bounds')
    print(put('native-lock.json',v),specs)
def main():
    receipt=js('native-lock.json')
    assert fh(OUT/'forecast.gz')==receipt['forecast']
    assert all(fh(k)==v for k,v in receipt['code'].items())
    items=unpack(OUT/'forecast.gz')
    summary=[]
    for name,case in items.items():
        x=case['commands']
        runs=[]
        for i in (0,1):
            f=OUT/(name+str(i)+'.gz')
            if not f.exists():put(f,native(i,'single',x))
            runs.append(unpack(f))
        notes=[];labels=[]
        if runs[0]!=runs[1] or type(runs[0])!=list or len(runs[0])!=128:
            notes=['not_dual'];labels=[None]*128
        else:
            for cmd,tree in zip(x,runs[0]):
                if len(tree)!=2:
                    notes.append('no_action');labels.append(None);continue
                a,b=tree
                assert a[18]&1 and b[0]==1 and a[2]==cmd[3] and a[8]==cmd[9]
                events=b[23:b.index(-401,23)]
                count=sum(n for kind,n in zip(events[1::4],events[3::4]) if kind==3)
                delta=b[2]-a[2]
                if delta!=count:
                    labels.append(None);notes.append('accounting');continue
                labels.append(delta)
        put(OUT/(name+'-proof.gz'),dict(labels=labels,notes=notes))
        counts=Counter()
        for i in range(64):
            u=slice(2*i,2*i+2)
            if None in labels[u]:counts['unknown']+=1;continue
            a,b=[case['pred'][k][u]==labels[u]for k in ('single','matched')]
            counts['single']+=int(a);counts['matched']+=int(b)
            counts['won']+=int(not a and b);counts['lost']+=int(a and not b)
            counts['changed']+=int(labels[2*i]!=labels[2*i+1])
        summary.append(dict(card=name,part=case['part'],roots=64,**{k:counts[k]for k in ('unknown','single','matched','won','lost','changed')},issue=','.join(sorted(set(notes)))))
    table('native-transfer',summary)
    for g in LISTS:
        print(g,*[sum(a[k]for a in summary if a['part']==g)for k in ('roots','unknown','single','matched','won','lost','changed')])
if __name__=='__main__':
    with job('native-'+sys.argv[1]):
        if sys.argv[1]=='lock':forecast()
        elif sys.argv[1]=='apply':main()
        else:raise ValueError()
