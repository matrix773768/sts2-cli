"""Local immutable inventory and lightweight source/report handoff."""
from env12 import *
import stat,msvcrt
from contextlib import contextmanager
TOP=OUT.parent
SEAL=OUT/'closed.json'
INV=OUT/'inventory.gz'
ZIP=TOP/'COMBAT-TREE-12-HANDOFF.zip'
LOCK='ba6b060fe65083e8c9ccc71bc8a9c7111c1e876993ccd3d4b7a3e65e4d1cdad1'
SECOND='841b3f1bf39a814f7d5dc0ad4187446f323fc56f37d42803c0c100f3c28aad33'
THIRD='005740cbf97c33c27c5aac4b82020f45c05855a64c5be67279c63f86c27f7a1e'
def index(p):
    assert p.resolve()==p and not p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
    return dict(bytes=p.stat().st_size,sha256=digest(p))
def light():
    return {p.relative_to(ROOT).as_posix():index(p)for d in (HOME,DOC)for p in sorted(d.iterdir())if p.is_file()}
def manifest():
    return {p.relative_to(TOP).as_posix():index(p)for d in (OUT,TOP/'jobs') for p in sorted(d.rglob('*'))
            if p.is_file()and p not in (INV,SEAL)}
@contextmanager
def exclusive():
    with (TOP/'lab.lock').open('r+b')as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def archive(files):
    prefix='COMBAT-TREE-12/'
    sums=''.join(v['sha256']+'  '+k+'\n'for k,v in sorted(files.items()))
    if not ZIP.exists():
        assert not SEAL.exists()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
            for name in files:z.writestr(prefix+name,(ROOT/name).read_bytes())
            z.writestr(prefix+'SHA256SUMS',sums)
        write(ZIP,buf.getvalue())
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None and len(z.namelist())==len(files)+1
        assert z.read(prefix+'SHA256SUMS').decode()==sums
        for k,v in files.items():assert sha(z.read(prefix+k))==v['sha256']
    return index(ZIP)
def check():
    assert digest(prev.OUT/'closed.json')==PARENT and digest(ten.OUT/'assignment.json')==PLAN
    assert digest(OUT/'freeze.json')==LOCK
    f=get('freeze.json')['binds']
    assert all(digest(HOME/n)==v for n,v in f['code'].items())
    assert digest(ROOT/'configs/rep-outer-official.json')==f['config']
    tag=get('freeze.json')['tag']
    assert digest(OUT/f'unified/{tag}/pin.json')==f['build']
    assert digest(OUT/f'unified/{tag}/tree9.exe')==f['exe']
    assert digest(OUT/'queue1/pin.json')==f['pack']
    assert '68 passed; 0 failed' in (OUT/'queue1/tests.txt').read_text()
    neg=get(f'tests/{tag}.json')
    assert digest(HOME/'verify12.py')==neg['source'] and len(neg['reject'])==9
    assert all(neg['reject'].values()) and neg['checks']['permutations']>=4
    r=read(DOC/'CHECKS.json')
    assert r['reviewer']==digest(HOME/'audit12.py') and r['review']==digest(OUT/'review.gz') and r['freeze']==LOCK
    cases=table(DOC/'SLOTS.csv')
    records={(z['group'],z['slot']):z for z in get('review.gz')['rows']}
    assert len(records)==len(cases)==len({(z['group'],z['slot'])for z in cases})==4352
    for v in cases:
        ref=records[v['group'],v['slot']]
        assert all(str(ref.get(k,''))==t for k,t in v.items() if k not in ('prior','retained','hp_diff'))
    import report12
    for z in table(DOC/'PAIRED.csv'):
        p=report12.select(cases,z['group'],z['cell']) if z['cell'] not in ('old','new','anchor') else [
            q for q in cases if z['group'] in ('all',q['group'])and q['anchor' if z['cell']=='anchor' else 'old']==str(int(z['cell']!='new'))]
        assert int(z['n'])==len(p) and abs(mean(int(a['T_hp'])-int(a['P_hp']) for a in p)-float(z['gain']))<1e-6
        assert int(z['wins'])==sum(int(a['T_won'])for a in p)and int(z['P_wins'])==sum(int(a['P_won'])for a in p)
    assert digest(HOME/'cross12.py')==r['cross']
    return r
def corrected():
    root=OUT/'repair'
    assert digest(root/'freeze.json')==SECOND
    lock=read(root/'freeze.json')
    assert lock['parent']==LOCK
    f=lock['binds']
    assert all(digest(HOME/n)==sha_ for n,sha_ in f['code'].items())
    assert all(get('freeze.json')['binds'][k]==f[k] for k in ('base','parent','plan','model','setup','weights','config'))
    assert digest(root/'build/b6/tree9.exe')==f['exe'] and digest(root/'build/b6/pin.json')==f['build']
    assert digest(root/'build/b6/inputs.json')==f['compiler']
    assert digest(OUT/'queue3/pin.json')==f['pack']
    assert digest(OUT/'tests/b6.json')==lock['tests']
    for k,v in get('queue3/pin.json')['files'].items():assert digest(OUT/'queue3'/k)==v
    assert digest(root/'final.json')==lock['first_edges']
    assert '72 passed; 0 failed' in (OUT/'queue3/tests.txt').read_text()
    tests=get('tests/b6.json')
    assert tests['code']==f['exe'] and all(tests['reject'].values()) and len(tests['reject'])==9
    assert tests['checks']['permutations']==4 and tests['checks']['checked']==tests['checks']['transitions']>0
    assert all(digest(OUT/'tests/repaired'/(k+'.gz'))==v for k,v in tests['records'].items())
    r=read(DOC/'B6_CHECKS.json')
    assert r['reviewer']==digest(HOME/'audit12.py') and r['review']==digest(root/'review.gz')
    assert r['freeze']==SECOND and r['cross']==digest(HOME/'cross12.py')
    records=read(root/'review.gz')['rows']
    assert len(records)==len({(q['group'],q['slot'])for q in records})==4352
    for z,v,t in zip(records,table(DOC/'B6_SLOTS.csv'),table(DOC/'SLOTS.csv'),strict=True):
        assert all(str(z.get(k,''))==j for k,j in v.items()if k not in ('prior','retained','hp_diff'))
        assert all(v[k]==t[k]for k in ('group','slot','cell','enc','donor','P_won','P_hp','anchor'))
        assert int(v['hp_diff'])==z['T_hp']-z['P_hp']
    from report12 import select
    for v in table(DOC/'B6_PAIRED.csv'):
        q=select(records,v['group'],v['cell'])
        assert int(v['n'])==len(q) and abs(mean(a['T_hp']-a['P_hp']for a in q)-float(v['gain']))<=1e-6
        assert int(v['wins'])==sum(a['T_won']for a in q)and int(v['P_wins'])==sum(a['P_won']for a in q)
    side=get('rebind/review.gz')
    assert side['reader']==digest(HOME/'recheck12.py')and side['plan']==digest(OUT/'rebind/plan.json')
    assert len(side['rows'])==98 and sum(v['same']==1 for v in side['rows'])==93
    assert sum(v['new']=='complete' for v in side['rows'])==94
    return r
def extension():
    root=OUT/'hive'
    assert digest(root/'freeze.json')==THIRD
    z=read(root/'freeze.json')
    assert z['parent']==SECOND and z['ref']==digest(OUT/'repair/review.gz')
    f=z['binds']
    assert all(digest(HOME/k)==v for k,v in f['code'].items())
    assert all(get('freeze.json')['binds'][k]==f[k]for k in ('base','parent','plan','model','setup','weights','config'))
    build=root/'unified'
    assert digest(build/'b7/tree9.exe')==f['exe']and digest(build/'b7/pin.json')==f['build']
    assert digest(build/'b7/inputs.json')==f['compiler']
    assert digest(OUT/'hive3/pin.json')==f['pack'] and digest(OUT/'tests/b7.json')==z['tests']
    assert '77 passed; 0 failed' in (OUT/'hive3/tests.txt').read_text()
    assert all(digest(OUT/'hive3'/k)==v for k,v in get('hive3/pin.json')['files'].items())
    controls=get('tests/b7.json')
    assert controls['code']==f['exe'] and len(controls['reject'])==9 and all(controls['reject'].values())
    assert controls['checks']['permutations']==4 and controls['checks']['checked']==controls['checks']['transitions']>0
    assert all(digest(OUT/'tests/hivecheck'/(k+'.gz'))==v for k,v in controls['records'].items())
    assert digest(root/'pilot.json')==z['pilot']
    assert all(digest(root/'dev'/(r['cell']+'-'+str(r['j'])+'.gz'))==r['hash']for r in get('hive/pilot.json')['rows'])
    r=read(DOC/'B7_CHECKS.json')
    assert r['freeze']==THIRD and r['review']==digest(root/'review.gz')and r['reviewer']==digest(HOME/'audit12.py')
    assert r['cross']==digest(HOME/'cross12.py')
    rows=get('hive/review.gz')['rows']
    assert len(rows)==len({(q['group'],q['slot'])for q in rows})==4352
    old={(v['group'],v['slot']):v for v in table(ten.DOC/'FIGHTS.csv')}
    for a,v,t in zip(rows,table(DOC/'B7_SLOTS.csv'),table(DOC/'B6_SLOTS.csv'),strict=True):
        assert all(str(a.get(k,''))==j for k,j in v.items()if k not in ('prior','retained','hp_diff'))
        assert all(v[k]==t[k]for k in ('group','slot','cell','enc','donor','P_won','P_hp','anchor'))
        assert int(v['hp_diff'])==a['T_hp']-a['P_hp']
    from report12 import select
    for v in table(DOC/'B7_PAIRED.csv'):
        q=select(rows,v['group'],v['cell'])
        assert int(v['n'])==len(q)and abs(mean(a['T_hp']-a['P_hp']for a in q)-float(v['gain']))<=1e-6
        assert int(v['wins'])==sum(a['T_won']for a in q)and int(v['P_wins'])==sum(a['P_won']for a in q)
    for v in table(DOC/'B7_DUAL.csv'):
        c=v['cell']
        q=[a for a in rows if v['group'] in ('all',a['group']) and c in ('all',a['cell'],'A'+a['cell'][0],
               'Boss'if 'Boss'in a['cell']else 'other','old' if a['old']else a['codec'],
               a['cell']+'_'+('old'if a['old']else a['codec']))]
        assert int(v['n'])==len(q)
        rival=[old[a['group'],a['slot']]for a in q]
        assert sum(a['T_won']for a in q)==int(v['wins']) and sum(int(a['T_won'])for a in rival)==int(v['dual'])
        assert abs(mean(a['T_hp']-int(b['T_hp'])for a,b in zip(q,rival))-float(v['gain']))<1e-6
    verify_comparisons(rows,old)
    return r
def verify_comparisons(rows,old):
    key=lambda a:(a['group'],a['slot'])
    expected={key(a):a for a in rows if a['status']=='complete'and (
        a['cell'].endswith('Boss') or not a['P_won']==a['T_won']==int(old[key(a)]['T_won']))}
    direct=table(DOC/'FIRST_DUAL.csv')
    assert len(direct)==len(expected) and {key(a)for a in direct}==expected.keys()
    active={key(a):a for a in direct if a['kind']in ('root_rank','changed_reference')}
    prices=table(DOC/'RANKING.csv')
    assert len(prices)==len(active)and {key(a)for a in prices}==active.keys()
    for a in prices:
        ref=active[key(a)]
        assert all(ref[k]==a[k]for k in ('cell','action','kind','dual','unified','p','enc','form'))
        assert 0<int(a['matching'])<int(a['menu'])and a['dual_index']!=a['unified_index']
        assert bool(a['dual_label']and a['unified_label'])==(a['action']=='1')
        for k in ('static','backed'):
            val=float(a['dual_'+k+'_excess'])
            assert val>=0 and (val==0)==bool(int(a['first_at_'+k]))
    prefix=table(DOC/'PREFIX.csv')
    assert len(prefix)==15
    for field in prefix:
        scope=field['scope'];change=field['change']
        rows0=[a for a in direct if (a['cell'].endswith(scope) or (a['unified']!=a['dual'] and
            (scope=='all_flips' or scope=='other_flips' and not a['cell'].endswith('Boss'))))]
        rows0=[a for a in rows0 if change=='all' or int(a['unified'])-int(a['dual'])=={'save':1,'loss':-1}[change]]
        assert len(rows0)==int(field['n']) and int(field['same_first'])==sum(a['action']!='1' for a in rows0)
        for name in ('identical','prior_commit','no_reference_index','changed_reference','root_rank'):
            assert int(field[name])==sum(a['kind']==name for a in rows0)
        for name in ('same','earlier','unified','dual','third'):
            assert int(field['p_'+name])==sum(a['p_side']==name for a in rows0)
    for z in table(DOC/'BLOCKERS.csv'):
        assert 0<=int(z['single'])<=int(z['first'])<=int(z['affected'])<=int(z['extended'])
    for a in direct:
        ref=expected[key(a)];dual=old[key(a)]
        assert a['dual_hp']==dual['T_hp'] and a['dual']==dual['T_won']
        assert (int(a['unified']),int(a['unified_hp']),int(a['p']))==(ref['T_won'],ref['T_hp'],ref['P_won'])
        if a['kind']=='identical':assert not a['action']and a['dual_hp']==a['unified_hp']
        else:assert int(a['action'])>=1 and a['dual_move']and a['unified_move']
    members=table(DOC/'CHOICES.csv')
    summary=table(DOC/'AGREEMENT.csv')
    assert len(members)==2*len(direct) and len(summary)==10
    for v in ('dual','unified'):
        part=[a for a in members if a['version']==v]
        assert len(part)==len(expected)and {key(a)for a in part}==expected.keys()
        for a in part:
            ref=expected[key(a)]
            assert int(a['p'])==ref['P_won'] and int(a['p_hp'])==ref['P_hp']
            against=ref if v=='unified'else old[key(a)]
            assert (int(a['v']),int(a['v_hp']))==(int(against['T_won']),int(against['T_hp']))
            assert int(a['first_different'])==int(a['action_number']=='1')
            assert int(a['same_tape'])==int(a['kind']=='identical')
        for scope in ('Boss','1Boss','2Boss','lost_to_P','won_vs_P'):
            z,=[a for a in summary if a['scope']==scope and a['variant']==v]
            sub=[a for a in part if (scope=='lost_to_P' and a['v']<a['p'] or
               scope=='won_vs_P' and a['v']>a['p'] or a['cell'].endswith(scope))]
            assert len(sub)==int(z['n'])
            if scope=='Boss':assert len(sub)==1152
            assert sum(a['v']>a['p']for a in sub)==int(z['save'])
            assert sum(a['v']<a['p']for a in sub)==int(z['loss'])
            assert sum(a['first_different']=='0'for a in sub)==int(z['first_agree'])
            assert sum(a['same_tape']=='1'for a in sub)==int(z['same_tape'])
            kinds=Counter(a['kind']for a in sub)
            assert all(int(z[k])==n for k,n in kinds.items())
def run(seal):
    with exclusive():
        files=light()
        checks=dict(b5=check(),b6=corrected(),b7=extension())
        jobs=[read(p)for p in (TOP/'jobs').glob('*.json')]
        assert all(not j['active']for j in jobs)
        for tool in 'engine12 dev12 compact12 join12 verify12 pilot12 panel12 audit12 report12 development12 gaps12 rebind12 recheck12 repair12 correction12 reaudit12 compare12 sensitivity12 dual12 hive12 hivepack12 hivepanel12 hiveaudit12 hivereport12 choices12 prices12'.split():
            assert any(j['args'][0]==tool and j['result']==0 for j in jobs)
        index_all=manifest()
        for r in table(DOC/'SLOTS.csv'):
            assert index_all['run01/physical/'+r['group']+'/'+r['slot']+'.gz']['sha256']==r['hash']
        for r in table(DOC/'B6_SLOTS.csv'):
            assert index_all['run01/repair/physical/'+r['group']+'/'+r['slot']+'.gz']['sha256']==r['hash']
        for r in table(DOC/'B7_SLOTS.csv'):
            assert index_all['run01/hive/physical/'+r['group']+'/'+r['slot']+'.gz']['sha256']==r['hash']
        for r in table(DOC/'REBIND.csv'):
            assert index_all['run01/rebind/physical/'+r['group']+'/'+r['slot']+'.gz']['sha256']==r['hash']
        if seal:
            verify();guard(True)
            assert not SEAL.exists()
            write(INV,orjson.dumps(index_all,option=orjson.OPT_SORT_KEYS))
            meta=dict(at=now(),branch=BRANCH,base=HEAD,parent=PARENT,files=files,checks=checks,inventory=index(INV),
             archive=archive(files),free=min(j['free']for j in jobs),peak=max(j['peak']for j in jobs),
             failures=[j['args']for j in jobs if j['result']],private_bytes=sum(v['bytes']for v in index_all.values()))
            write(SEAL,meta)
        obj=read(SEAL)
        assert obj['files']==files and obj['checks']==checks and obj['archive']==archive(files)
        assert obj['inventory']==index(INV) and index_all==read(INV)
        info('sealed',digest(SEAL),obj['archive'],obj['free'],obj['peak'],obj['failures'],obj['private_bytes'],watch())
if __name__=='__main__':
    assert sys.argv[1:] in (['seal'],['verify'])
    run(sys.argv[1]=='seal')
