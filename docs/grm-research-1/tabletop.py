"""Single-turn development, deterministic micro4 projections. Public inputs and rule space."""
from lab import *
from itertools import permutations,product
ROOT4=E/'grm-4/main'
GAME=D/'turn'
TRAIN='StrikeIronclad DefendIronclad TwinStrike IronWave Slimed Feed Impervious'.split()
BUFF='Inflame Prowess FeelNoPainCard JuggernautCard'.split()
OTHER='StrikeSilent DefendSilent Anger ShrugItOff PommelStrike Deflect Slice Backstab Dash Pounce TheHunt Shatter Maul Exterminate Peck MinionDiveBomb MinionSacrifice Shiv'.split()
HITS=dict(TwinStrike=2,Maul=2,Exterminate=4,Peck=4)
NAMES=TRAIN+BUFF+OTHER
def call(k,mode,commands):
    assert k in (0,1) and mode in ('tree','single','catalog')
    a=ROOT4/f'trace{k}.exe'
    assert fh(a)==js('native-lock.json')['engines'][k]
    text=''.join(' '.join(str(int(i)) for i in x)+'\n'for x in commands)
    v=subprocess.run([a,mode],input=text.encode(),capture_output=True,cwd=X/'tmp',creationflags=0x08000000,timeout=90)
    if v.returncode:raise RuntimeError(v.stderr[:300])
    if mode=='catalog':
        cat=json.loads(v.stdout)
        assert sha(raw(cat))==js('native-lock.json')['catalog']
        return cat
    z=[json.loads(line)for line in v.stdout.splitlines()]
    assert len(z)==len(commands)
    return z
def deck():
    v=call(0,'catalog',[])
    assert v==call(1,'catalog',[])
    chosen={}
    for a in v:
        if a['id'] not in NAMES:continue
        name=a['id']
        for u,c in enumerate(a['forms']):
            assert a['on']and c['actual']==name and c['up']==bool(u)and c['cost']>=0 and not c['unplayable']
            chosen[name+'+'*u]=[2*a['idx']+u,c['cost'],c['attack'],c['block'],int(c['exhaust']),HITS.get(name,int(c['attack']>0))]
    assert len(chosen)==2*len(NAMES)
    put(GAME/'deck.json',chosen)
    return chosen
def cmd(seed,hand,state):
    # state=(energy,hp,armor,preblock,str,dex,listener1,listener2,ashes)
    e,h,a,b,s,d,f,j,z=state
    assert z in (0,3)
    return [seed,2*int(bool(z)),70,b,e,h,a,s,d,f,j,0,0,8,*[w[0]for w in hand]]
def dual(tag,commands,mode='single',split=48):
    base=GAME/tag
    put(base/'commands.gz',commands)
    checks=[]
    for i in range(0,len(commands),split):
        a=commands[i:i+split]
        pair=[]
        for k in (0,1):
            f=base/f'raw{i}-{k}.gz'
            if not f.exists():put(f,call(k,mode,a))
            pair.append(unpack(f))
        assert pair[0]==pair[1]and len(pair[0])==len(a)
        for cmd0,rows in zip(a,pair[0]):
            assert rows[0][:11]==[0,70,cmd0[3],cmd0[4],cmd0[5],cmd0[6],*cmd0[7:12]] and rows[0][21]==(1<<(len(cmd0)-14))-1
            checks.append(rows)
        safety()
        if (X/'PAUSE').exists()or left()<6000:raise InterruptedError()
    return checks
def readings(row):
    return [row[3],row[4],row[5],row[2],*row[6:10]]
def collect():
    choices=deck()
    rows=[]
    for g in range(6):
        for i in range(4):
            ev=[0]*5
            if g:ev[g-1]=(3 if g==5 else 2+i)
            for name in TRAIN+BUFF:
                for upgrade in (0,1):
                    key=name+'+'*upgrade
                    a=choices[key]
                    state=[4,[75,3,18,61][i],[0,1,9,3][i],i,*ev]
                    rows.append([name in BUFF,key,a,state,g,i])
    commands=[cmd(20403010+i,[a],state)for i,(_,_,a,state,_,_)in enumerate(rows)]
    traces=dual('teach',commands)
    ok=[];bad=[]
    for row,trace in zip(rows,traces):
        ability,key,a,state,g,i=row
        if len(trace)!=2:bad.append(key);continue
        ok.append([key,a,state,g,i,readings(trace[1])])
    print('single',len(rows),'usable',len(ok),'missing',Counter(bad))
    assert not bad
    put(GAME/'examples.gz',ok)
    buf=defaultdict(set)
    for name,a,x,g,i,y in ok:
        delta=tuple(v-u for u,v in zip(x[4:8],y[4:8]))
        if any(delta):buf[name].add(delta)
        assert x[0]-y[0]==a[1]
    print(buf)
if __name__=='__main__':
    with job('turn-singles'):collect()
