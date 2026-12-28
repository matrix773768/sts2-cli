"""Identity metadata and public receipts only. Blind occupancy is tested without reading blind donors."""
from siteeb import *
from functools import lru_cache
PINS={'combat-tree-3':'468a0132a73211ffc1bbee7dc2a9543c258909d5143cc3c87a62ed77475a8608',
      'combat-tree-4':'9e0fad4bc52496c14cf12d66b1ec71fa2bda5acf7eec221237356960c02fb51a',
      'combat-tree-5':'b3be26fd5be1dd1c891fae6facad7523d43a29455d43615a09d2f1219e17cfe4',
      'combat-tree-6':'aebdd97a3a78ea43e36d7d28be0460892bb780db98cae00cfa0bdeacc67f4caa',
      'combat-tree-7':'6c6f8cda4e25fc73ffe1bf5a85d749d9dcb3de9ef826805bd849fdbe9b5a3fd8',
      'combat-regret-1':'7a1a8794a7f081d24a04865ed1267970cfdbf868f6c09cfb4bfe1bf4d7258272'}
P_CONFIG=dict(cap=192,challenge=2,dose=2,guard=True,identity=True,kernel=0,micro=0,mode=2,nshare=False,nticks=True,pack=True,trace=False,variant=6)
def occupied(bits,n):
    for k in (513773,679843,1282133,1702567,7010231):
        v=n+k
        for j,m in [(30,0xbf58476d1ce4e5b9),(27,0x94d049bb133111eb)]:v=((v^(v>>j))*m)&((1<<64)-1)
        x=(v^(v>>31))&((1<<28)-1)
        if not bits[x//8]&(128>>(x%8)):return False
    return True
BITS=ROOT.parent/'OUTER-DATA-1/tmp/occupied.bits'
GATE=ROOT/'docs/outer-data-1/live/occupancy.json'
def ancestry():
    # Verify parent relationships before consulting the archived authority.
    for name,stamp in PINS.items():assert digest(LOG/name/'run01/closed.json')==stamp
    dirs=[LOG/f'combat-tree-{j}/run01' for j in range(3,8)]
    three,four,five,six,seven=dirs
    roles=read(four/'roles.json')
    assert roles['registry']==native.NN5 and roles['excluded3']==136
    assert digest(three/'roster.gz')==read(three/'lock.json')['roster']
    assert roles==read(six/'start.json')['origin']
    assert digest(four/'roles.json')==read(four/'closed.json')['private']['roles.json'][1]
    assert read(six/'start.json')['tree5']==PINS['combat-tree-5']
    t7=read(seven/'start.json');r=read(LOG/'combat-regret-1/run01/start.json')
    assert digest(six/'pool.gz')==t7['cohort']==r['pool']==read(six/'start.json')['worlds']
    assert t7['pilot']==r['dev']==digest(four/'groups/pilot.gz')
    assert digest(four/'groups/native.gz')==t7['native']
    assert r['t7']==PINS['combat-tree-7']and t7['t6']==PINS['combat-tree-6']
    return {**PINS,'tree4_roles':digest(four/'roles.json'),'tree6_pool':r['pool'],'tree3_roster':digest(three/'roster.gz')}
def fixed(base,g):
    c,bb,cfg,exe=base.b.packages();files=read(base.Z/'contracts.json')
    assert files['configs']==cfg and cfg[0]==P_CONFIG and files['bin']==exe
    assert files['build']==digest(c.U/'build.json') and all(digest(ROOT/n)==h for n,h in files['host'].items())
    assert digest(LOG/'combat-optimal-4/run01/lock.json')==files['lock']
    checked=base.b.check_sources()
    assert checked==read(base.Z/'verified-base.json')
    src=LOG/'combat-kernel-2/run01/build/h2/source/src/setup.rs'
    rule=src.read_text('utf8')
    assert all(s in rule for s in ['GameVersion::V0_113_0','CharacterId::Ironclad, 10','with_run_seed(master)','canonicalize_seed(&format!("INFRA3A{seed}"))'])
    aux=read(LOG/'combat-optimal-5/run01/build/g3/meta.json')['binary']
    assert digest(LOG.parent/aux['path'])==aux['sha256']=='f49d7ec50373cf55ea61a939084fe244092029a16cf2120346df9ce621f9d9bd'
    assert exe['sha256']=='2a2ecd058ebaeb640bdddfc02fb7a0c6a81d135e5efeed9232a5bdb6ecd0fc13'
    return dict(version='0.113.0',character='Ironclad',ascension=10,mode='NoSL',config=cfg[0],native=exe,observer=aux,inputs=checked,
                outer=files['build'],host=files['host'],setup=digest(src),contract=digest(base.Z/'contracts.json'))
def oldindex():
    pins=native.file_pins();plan=native.check_old();prior=read(native.TREE/'closed.json')['private']
    roster=panel.old();lookup=[];groups=Counter()
    for i in range(64):
        key=f'acquired/{i}.gz';f=native.TREE/key;assert digest(f)==prior[key][1]
        # The protected battle is never restored. Only read its file's existing sealed hash.
        ref=None if i==44 else {r['key']:r for r in read(f)['rows']}
        for r in (r for r in roster if int(r['key'].split('_')[0])==i):
            assert r['donor']==panel.tag(plan[i])and r['key']!='44_6'
            if ref is not None:
                u=ref[r['key']]
                assert u['donor']==r['donor']and u['prefix']['enc']==r['enc']and u['prefix']['room']==r['room']
            groups[r['cohort']]+=1
            lookup.append(dict(key=r['key'],enc=r['enc'],source=key,identity=r['donor'],archive=prior[key][1],role='regression_only'))
    assert groups==dict(HARD=91,NORTH=49,SOUTH=49)
    return dict(groups=groups,files=pins,rows=lookup)
def extra(base,g):
    start=now();before=guard();ids=g.identity
    pins=ancestry();print('ancestors',len(pins),flush=True)
    origin=LOG/'combat-nnue-5/run01/origin.json'
    assert digest(origin)==read(origin.parent/'closed.json')['private']['origin.json'][1]
    bits=BITS.read_bytes();gate=read(GATE)
    assert sha(bits)==gate['file']['hash']=='1e0414128545e8fe5e4e5ece5206009642bf2e64c82c8b5e3a002965d70338ce'
    assert len(bits)*8==gate['bits'] and gate['covered']==7061144 and not gate['falseNegative']
    assert digest(LOG/'outer-data-1/run01/streams.json')==gate['streams']
    deep=ROOT/'docs/combat-deep-1/deep-exclude.gz';dd=read(deep)
    assert digest(deep)=='3de9239187ca35c9685aeaab9e80fa12b05a0c41abb9253eaa4a6e5a850c7aa3'
    assert dd['occupancy']==gate['file']['hash'] and len(dd['rows'])==62854
    assert dd['this']==digest(deep.parent/'roster.gz')
    more=set();direct=set()
    for s,m,l in dd['rows']:
        d=ids(s);assert str(m)==d['master']and l==d['low32'];more.add(s)
    old=read(LOG/base.access.NIGHT/'roles.gz')
    for group in old.values():
        for _,_,s,m,l in group:
            d=ids(s);assert d['master']==m and d['low32']==l;more.add(s)
    for s,m,_ in read(origin)['worlds']:
        assert ids(s)['master']==m;more.add(s)
    route=ROOT/'experiments/outer-route-p2/results/exclude.csv'
    for row in table(route):
        identity=ids(int(row['seed']))
        assert all(str(identity[k])==row[k]for k in panel.FIELDS)
        more.add(identity['seed'])
    xl=LOG/'outer-xl-1/run01/registry.gz';assert read(xl)['gate']==sha(bits)
    for group in read(xl)['worlds'].values():
        for y in group:
            assert aliases(y)==aliases(ids(y['seed']));more.add(y['seed'])
    print('historical metadata',len(more),flush=True)
    assert len(base.access.load_dev())==8192
    pins.update(od1=digest(GATE),occupancy=sha(bits),deep=digest(deep),nn5_origin=digest(origin),xl=digest(xl),
        access=digest(base.access.RECEIPT),route=digest(route),roles=digest(LOG/base.access.NIGHT/'roles.gz'),
        identity=digest(ROOT/'experiments/outer-replay-0/rp_worlds.py'),rule=digest(ROOT/'experiments/combat-tree-1/source.py'))
    # Blind test membership only. Screen the entire possible stream, including reserve suffixes.
    count=Counter();screened=set()
    for j in range(64*panel.NRESERVE):
        s=3560000000+int(sha(f'{panel.SCOPE}/candidate/{j}'.encode())[:16],16)%10000000
        if s in screened:continue
        screened.add(s);d=ids(s)
        for v in (s,d['low32']):
            if occupied(bits,v):direct.add(str(v));count['occupied']+=1
            if v<2097152:direct.add(str(v));count['controlled_guard']+=1
    return dict(seeds=sorted(more),aliases=sorted(direct),sources=[dict(at=start,free=before['free'],pins=pins,stream=len(screened),
                checks=count,denied='legacy occupied bits, controlled IDs < 2^21, reserved and active physical aliases')])
def launch():
    assert not OUT.exists()and not git('diff','--cached','--name-only')
    ac,base,g,h=setup()
    old=oldindex();print('old',old['groups'],flush=True)
    src=fixed(base,g);print('pinned',src['version'],len(src['inputs']['weights']),flush=True)
    extra_data=extra(base,g)
    pending=OUT.parent/'prep'/f'{time.time_ns()}.json';write(pending,extra_data)
    v=native.prepare(base,g,pending);assert len(v['plan'])==2048
    extend=dict(start=START,registered=now(),purpose='A1 Elite/Boss evaluation only, all 2048 exclusive including unused suffix. No training.',
          alarms=guard(),sources=src,code=codepins(),parent=digest(native.TREE/'closed.json'),history=sha(raw(old)),rules='ExpectAFight and (HellraiserCard or PowerPotion)')
    v['panel1']=extend
    writeout('extra.json',pending.read_bytes());writeout('regression.json',old)
    writeout('registry.json',v)
    write(OUT.parent/'reserved.json',dict(registry=digest(native.REG),worlds=v['plan'],usage=extend['purpose'],at=extend['registered']))
    print('registered',len(v['plan']),digest(native.REG),v['n_denied'])
def verified(base,g):
    reg=read(native.REG);lock=reg.pop('panel1')
    codes(lock['code']);assert read(OUT.parent/'reserved.json')['registry']==digest(native.REG)
    assert read(OUT.parent/'reserved.json')['worlds']==reg['plan']
    assert reg==native.prepare(base,g,OUT/'extra.json')
    assert lock['sources']==fixed(base,g)
    assert sha(raw(get('regression.json')))==lock['history']
    assert read(GATE)['file']['hash']==digest(BITS)
    assert digest(ROOT/'experiments/combat-tree-1/source.py')==get('extra.json')['sources'][0]['pins']['rule']
    return reg['plan'],digest(native.REG)
if __name__=='__main__':launch()
