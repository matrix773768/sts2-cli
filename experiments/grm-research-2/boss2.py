"""Natural training worlds only, never select by victory. One unforced trajectory per initial world."""
from menus2 import *
def batch():
 z=[['L',r['seed'],'outer-bv-8/main/'+r['path'],r['source']]for r in sources()[3584:]]
 for i in range(1,14):
  d=B/f'G{i:04d}'
  seal=read(d/'seal.json')
  assert seal['generation']==i and not seal['severe']and seal['artifacts']['inventory.gz']['sha']==fh(d/'inventory.gz')
  for f,(_,h) in sorted(read(d/'inventory.gz')['files'].items()):
   if '/training/'in f and f.split('/')[2].isdigit() and f.endswith('-P.gz'):
    z.append([f'P{i}',int(Path(f).name.split('-')[0]),'outer-bv-9/main/'+f,h])
 assert len(z)==len({r[1]for r in z})
 return z
def one(row):
 group,s,path,h=row;p=ROOT/path
 assert fh(p)==h
 a=read(p);w=a['world'];assert a['seed']==s and a['verified']and a['verification']=='FULL'and not a['forced']
 out=[]
 for b in w['od_entries']:
  f=next((u for u in w['settled']if u['room']=='Boss'and u['enc']==b['boss']),None)
  if f is None:
   assert a['status']=='ActionLimit';continue
  # od_entries occur before in-room triggers. Control by pre-entry HP only.
  deck=[cn(c)for _,c in b['deck']]
  out.append(dict(boss=b['boss'],a=b['act'],h=b['hp'],m=b['max'],g=b['gold'],deck=deck,relic=b['relics'],pot=b['potions'],y=int(f['win']),start=f['entry'],end=f['hp'],enc=[c['enchantments']for _,c in b['deck']]))
 return dict(s=s,group=group,status=a['status'],entries=out)
def split(pair):
 i,chunk=pair;dest=U/f'entrances/{i:04d}.gz'
 if not dest.exists():put(dest,[one(x)for x in chunk])
 x=read(dest);assert [v['s']for v in x]==[r[1]for r in chunk];return len(x)
def training():
 return [x for i in range(0,len(read(U/'boss-src.gz')),128)for x in read(U/f'entrances/{i//128:04d}.gz')]
def get(n):
 t=time.monotonic();z=batch();put(U/'boss-src.gz',z)
 with ProcessPoolExecutor(n)as ex:
  c=0
  for j in ex.map(split,[(i//128,z[i:i+128])for i in range(0,len(z),128)]):
   c+=j
   if c%2048==0 or c==128 or c==len(z):update('entrance',c,len(z),t)
 print(len(z),Counter(z['status']for z in training()))
if __name__=='__main__':
 with job():get(int(sys.argv[1]))
