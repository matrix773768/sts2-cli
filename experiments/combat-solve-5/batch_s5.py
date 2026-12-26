from open_s5 import *
from perf4s import timed
from contextlib import contextmanager
REGRESS=(6,10,17,22,27,32)
def group(r,d):
    if not d['blocks']:return 'open'if r['stage']=='deny'else 'legacy'
    return d['blocks'][0]if len(d['blocks'])==1 else 'multi'
def design():
    old=read(Z4s/'selected.gz');rows=parent()
    data=read(Z/'b0.gz')
    used={r['donor']for r in old}|{r['donor']for r in rows if r['used']}
    choices=[];enemies=Counter();features=Counter()
    def add(r,role,unit):
        choices.append(dict(rank=r['rank'],key=sha(raw([r['entry'],r['donor']])),role=role,target=unit))
        used.add(r['donor']);enemies[r['foe']]+=1;features.update(set(r['extra']+r['pots']))
        print(len(choices),role,unit,r['rank'],r['room'][0],r['foe'],r['extra'],r['pots'])
    for i in REGRESS:add(old[i-1],'reg','C%02d'%i)
    def pick(role,unit,room='Normal',prefer=lambda r:True):
        part='probe'if role=='transfer'else 'build'
        options=[r for r,d in zip(rows,data,strict=True)if group(r,d)==unit and r['part']==part and r['donor']not in used]
        def priority(r):
            feat=set(r['extra']+r['pots'])
            return (not prefer(r),r['room']!=room,enemies[r['foe']],-sum(not features[k]for k in feat),int(r['rank']))
        add(min(options,key=priority),role,unit)
    for name in ('Cinder','joint.roster-effects','Pillage','joint.consumable','joint.effects'):
        pick('pilot','open','Weak'if name=='Pillage'else 'Normal',lambda r:name in r['extra']+r['gaps'])
    assert len(choices)==11
    for name in ('StampedeCard','joint.modifier','joint.listeners','Shockwave','Offering','roll','joint.summon-or-control','DemonFormCard'):
        pick('debug','open',prefer=lambda r:name in r['extra']+r['gaps'])
    for i in range(7):pick('debug','strength.intent','Weak'if i in (1,4)else 'Normal')
    for i in range(5):pick('debug','pair.codec','Weak'if i else 'Normal',lambda r:i==0 or (i==1 and len(set(r['pots']))==1) or i>1 and bool(set(r['pots'])&{'FirePotion','WeakPotion','VulnerablePotion'}))
    for i,unit in enumerate(['strength.intent']*3+['pair.codec']*2+['open']*3):pick('transfer',unit,'Weak'if i==4 else 'Normal')
    assert len(choices)==39
    save('panel.gz',choices)
def panel():
    m={r['rank']:r for r in parent()}
    items=read(Z/'panel.gz')
    rows=[dict(m[v['rank']],**v,case='S%02d'%(i+1))for i,v in enumerate(items)]
    assert len({r['donor']for r in rows})==len(rows)==39
    for r in rows:
        assert r['key']==sha(raw([r['entry'],r['donor']]))
        if r['role']=='transfer':assert r['part']=='probe' and not r['used']
    return rows
@contextmanager
def service(tag):
    if tag in ('b0','r4'):u=Logged('candidate')
    else:
        from fixed_s5 import New
        u=New(tag)
    try:yield u
    finally:
        if u.p.poll()is None:u.close()
def enter(f,u,tag):
    if tag in ('r4','b0'):return inspect(f,u)
    from fixed_s5 import fixed
    return fixed(f,u)
def fresh(f,tag):
    if tag in ('r4','b0'):return Extended(f)
    from fixed_s5 import BoundGame
    return BoundGame(f)
def lock0():
    assert libs()==read(D4s/'LOCK.json')['library']
    for k in ('b0.json','b0.gz','panel.gz'):assert (Z/k).exists()
    b=read(Z/'b0.json')
    assert b['code']==hashfile(H/'open_s5.py') and b['binary']==BINARY
    assert hashfile(Z/'b0.gz')==b['data']
    save('preregister.json',dict(at=now(),cases=hashfile(Z/'panel.gz'),binary=BINARY,config=CONFIG,scope=b,design=hashfile(H/'batch_s5.py')))
def one(r,x,lab,tag,mode):
    start=time.perf_counter_ns()
    with service(tag)as u:
        f=x['f'];t=clock2(u,lab)
        a,g=enter(f,u,tag)
        if a['static']:verify_menu(f,g,u,a)
        if a['blocks']:return dict(rank=r['rank'],denied=a['blocks'])
        if tag=='r4':assert assess(u,r,f)[0]!='deny'
        elapsed=cost2(t,clock2(u,lab))
        z=record(lab,u,r,x,mode,lambda frame:fresh(frame,tag))
        z.update(events=u.events,admission=elapsed,total_ns=time.perf_counter_ns()-start)
        return z
def run(tag,stage):
    if stage=='pilot':design();lock0()
    assert read(Z/'preregister.json')['cases']==hashfile(Z/'panel.gz')
    if stage=='final':
        from fixed_s5 import locked5
        locked5(tag)
    sub=[r for r in panel()if (r['role']=='pilot'or r['target']=='C06')and stage=='pilot'or stage=='b0'and r['role']!='transfer'and r['role']!='pilot'and r['target']!='C06'or stage=='dev'and r['role']!='transfer'or stage=='final']
    data=actual(sub);lab=Host()
    try:
        for i,r in enumerate(sub):
            path=f"{stage}/{tag}/{r['case']}.gz"
            if (Z/path).exists():continue
            x=data[r['entry']];pair={}
            for mode in ((i%2,1-i%2)if stage in ('final','b0','pilot')else (2,)):
                try:
                    z=one(r,x,lab,tag,mode)
                except Exception:
                    z=dict(error=traceback.format_exc()[-1000:])
                pair['UDV'[mode]]=z
                if 'error'in z or 'denied'in z:break
            if 'D'in pair and 'U'in pair and not any('error'in v for v in pair.values()):
                try:same(pair['D'],pair['U'])
                except AssertionError:pair['error']='dispatch divergence'
            save(path,pair)
            print(r['case'],r['target'],z.get('loss'),len(z.get('states',[])),sum(q['edges']for q in z.get('quotes',[])),round(z.get('wall',0)/1e6,1),z.get('denied')or z.get('error','')[-360:]or pair.get('error',''))
    finally:lab.close()
if __name__=='__main__':run(*sys.argv[1:])
