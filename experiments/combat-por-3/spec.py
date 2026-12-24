"""Control plane: public inputs only in the policies; prior full worlds provide physical prefixes."""
from pobase import *
import brotli,gc,statistics,multiprocessing as mp
def config(arm,detail=False):
 if arm=='Off':return PARENT.copy()
 if arm=='L':return dict(mode=0)
 c=dict(PARENT,por3=True,detail2=detail)
 if arm=='P':return c
 if arm=='Ref':return dict(PARENT,cap=384,trace=True)
 parts=arm[1:].split('_');b=int(parts[0])
 assert 1<=b<=192
 c['native']=b
 if arm[0]=='A':
  c.update(planner=3,expand=int(parts[1])if len(parts)>1 else 24576//b,k=int(parts[2])if len(parts)>2 else 12,depth=5)
 else:assert arm[0]=='W'
 return c
def tone(a,gate=True,public=False):
 import pocold
 x=pocold.core(a)
 for t in x['search']:t.pop('elapsed3',None)
 if gate:x['admission']=[{k:v for k,v in g.items()if k!='ns'}for g in a['world']['por']['light']['routes']]
 if public:x.pop('public',None)
 return x
def commit(t,w):
 j=t['step'];ix=t.get('chance_override',t.get('chosen'))
 if ix is None:return [w['tape'][j]]
 k=t.get('ending_recovery',{}).get('executed',ix)
 return t['options'][k]['actions']
def position(t,w):
 row=next(p for p in w['por']['public'] if p['step']==t['step'])
 return sig([row['legal'],row['masked'],row['board'],t['legal'],t['actor'],t['turn']])
def rootsel(a):
 w=a['world'];z=w['search_log'];s=a['seed']
 h=sig(['POR3-uniform-all-P-root-v1',ZIPHASH,s])
 k=random.Random(int(h,16)).randrange(len(z))
 j=z[k]['step']
 i=max(i for i,e in enumerate(w['settled'])if e['entry_step']<=j)
 return i,j-w['settled'][i]['entry_step'],k,h
def dump(f,value):
 assert f.suffix=='.br'
 buf=orjson.dumps(value,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)
 data=brotli.compress(buf,quality=4,lgwin=22)
 return put(f,data),len(data),len(buf)
def unpack(f,h=None):
 b=f.read_bytes()
 if h:assert sha(b)==h
 return orjson.loads(brotli.decompress(b))
def checkgate(t,g,c):
 s=t['stats']
 assert 0<s['steps']<=192 and s['root_tried']<=s['legal']==s['admitted']==t['legal'] and s['invalid']==0
 assert t['elapsed3']>=t['generation_ns']
 assert s['steps']==sum(g[k]for k in 'extra root primary rescue fallback wide plan'.split())
 assert g['nominal']==c.get('native',192)
 assert not (g['extra']>g['credit'] or g['light']>c.get('expand',0))
 assert g['rescue']==max(0,s['steps']-g['nominal'])
 assert not g['rescue'] or g['upgrade']in [1,2,3]
 assert s['root_tried']==s['legal'] or s['steps']==192
 assert g['class']in ([1,2,3]if 'planner'in c else [4]if 'native'in c else [0])
 if g['class']in (1,2):
  assert g['rt'][4]+g['rt'][6]==s['steps']
  assert g['class']!=1 or g['extra']==g['credit']==0
  assert not g['fallback'] and not g['wide']
 ends=set()
 for q in t['options']:
  assert q['end'].get('terminal') or q['end']['phase']=='PlayerTurnStart'
  k=tuple(q['actions']);assert k and k not in ends;ends.add(k)
 obs={tuple(p['prefix']+[p['reveal_action']])for p in t['prefixes']if 'event'in p}
 assert len(obs)==s['chance']
 for path in ends:
  assert not any(path[:i]in obs for i in range(1,len(path)+1))
 if c.get('detail2'):
  for k,m,u in g['labels']:assert g['offers'][k] and t['options'][m]['actions']==u
  for u,m in g['dups']:assert not t['options'][m]['end'].get('terminal') and tuple(u)not in ends
def checkall(a,c,isfight):
 import poread
 stats=poread.one(a,c,a.get('offset',0),isfight)
 w=a['world']
 if c.get('por3'):
  assert stats['combat']==0
  for t,g in zip(w['search_log'],w['por']['light']['routes'],strict=True):
   checkgate(t,g,c)
   pos=t['step'];path=commit(t,w)
   assert w['tape'][pos:pos+len(path)]==path
 return stats
def heritage(i,tag='AD'):
 row=read(PQ/'runs'/tag/'rows'/f'{i}.gz')[0]
 return prev(tag,i,row['arm'],0)
def openroot(a,k,n):
 import poentry
 j,p,_,_=rootsel(a) if k<0 else (k,n,None,None)
 f=a['world']['settled'][j];b=poentry.encounter(a,j)
 return b,[v[1]for v in f['actions'][:p]]
def prior(a,b):
 from pocold import field_diff
 x,y=tone(a,False),tone(b,False)
 assert x==y,field_diff(x,y)
 return sig(x)
