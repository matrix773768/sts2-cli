"""Local-only namespace, no historical writer imports."""
from pathlib import Path
import os,sys,shutil,gzip,orjson,hashlib,subprocess,time,datetime,collections,math,csv,json
from collections import Counter,defaultdict
from fractions import Fraction as F
X=Path(__file__).resolve().parent
R=X.parents[1];W=R.parent;A=W/'sts2-assets';L=A/'experiment-logs';K=L/'combat-optimal-4/run01'
D=R/'docs/combat-optimal-4';KIT=W/'CombatLab25/kit/COMBAT-OPTIMAL-4'
K2=L/'combat-kernel-2/run01';CORE=L/'combat-por-2/run01/build/guarded/simulation/crates'
IDS=['CUBEX_CONSTRUCT_NORMAL', 'FLYCONID_NORMAL', 'FOGMOG_NORMAL', 'INKLETS_NORMAL', 'MAWLER_NORMAL', 'RUBY_RAIDERS_NORMAL', 'OVERGROWTH_CRAWLERS', 'NIBBITS_NORMAL', 'SLIMES_NORMAL', 'SLITHERING_STRANGLER_NORMAL', 'SNAPPING_JAXFRUIT_NORMAL', 'VINE_SHAMBLER_NORMAL', 'CORPSE_SLUGS_NORMAL', 'CULTISTS_NORMAL', 'FOSSIL_STALKER_NORMAL', 'GREMLIN_MERC_NORMAL', 'HAUNTED_SHIP_NORMAL', 'LIVING_FOG_NORMAL', 'PUNCH_CONSTRUCT_NORMAL', 'SEAPUNK_NORMAL', 'SEWER_CLAM_NORMAL', 'TWO_TAILED_RATS_NORMAL']
ONE=L/'combat-optimal-3/run01'
PAR=R/'docs/combat-optimal-3'
import itertools
CARDS='Bludgeon IronWave PommelStrike ShrugItOff Inflame Impervious'.split()
COMB=[()]+[(j,)for j in range(6)]+list(itertools.combinations_with_replacement(range(6),2))+[(),(0,0,0),(0,0,3),(1,2,4)]
DECKS=['+'.join(CARDS[k]for k in a)or ('DEL_B'if j==28 else 'D0')for j,a in enumerate(COMB)]
def cell(i,a):return f'{i}-{a:02}'
def seed(s,i,a,rev=0):return 2048*s+32*a+i
def sha(b):return hashlib.sha256(b).hexdigest()
def hashfile(f):return sha(f.read_bytes())
def raw(v):return orjson.dumps(v,option=orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS)
def read(f):
    b=f.read_bytes()
    return orjson.loads(gzip.decompress(b)if f.suffix=='.gz'else b)
def guard(reserve=3e9):
    free=shutil.disk_usage(K).free
    assert free>70e9+reserve and not (K/'closed.json').exists()
    return free
def put(f,v):
    guard()
    assert K in f.resolve().parents
    f.parent.mkdir(exist_ok=True,parents=True)
    b=v if type(v)==bytes else raw(v)
    if f.suffix=='.gz':b=gzip.compress(b,compresslevel=2,mtime=0)
    if f.exists():assert f.read_bytes()==b,f
    else:
        tmp=f.with_name(f.name+str(os.getpid())+'.partial')
        with tmp.open('xb')as o:o.write(b)
        tmp.rename(f)
    return sha(b)
def table(name,data):
    with (D/(name+'.csv')).open('x',encoding='utf8',newline='')as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a]).decode().strip()
def source(p):return {f.relative_to(p).as_posix():hashfile(f)for f in p.rglob('*')if f.is_file()}
def native(label='v1'):
    return K/'build'/label/'lab.exe'
