"""The explicit comparison boundary. Preserve search statistics, B/C proofs and even byte counters."""
from pfbase import *
PROFILE='actor_encoding_ns actor_forward_ns binding_ns identify_ns key_pipe_ns observe_ns physics_ns prefix_ns query_serial_ns query_write_ns sample_ns snapshot_ns world_ns'.split()
RAW='policy_ns od_ns cpu service_s'.split()
PROOF='actual_s outside_s b_proof_s c_proof_s'.split()
HOST='decode_ns episode_read_decode_ns expand_cards_ns outside_ns pipe_read_and_native_ns reply_ns'.split()
def without(v,k):
 return {s:x for s,x in v.items()if s not in k}
def material_core(a):
 return dict(without(a,RAW),proof=without(a['proof'],PROOF))
def receipt_core(e):
 out=dict(e)
 out['search']=[without(x,('generation_ns',))for x in e['search']]
 for k in 'bc':
  out[k]=[dict(row,samples=[dict(v,native_profile=without(v['native_profile'],PROFILE))for v in row['samples']])for row in e[k]]
 out['profile']=without(e['profile'],PROFILE)
 h=without(e['host'],HOST)
 # Host byte counters include decimal serializations of timers.
 for z in ['episode_bytes','request_bytes','reply_bytes']:h.pop(z,None)
 h['C_score']={k:without(g,('c_encode_pack_other_ns','c_forward_ns'))for k,g in h['C_score'].items()}
 out['host']=h
 return out
def baseline(r):
 return dict(seed=r['seed'],source=r['source'],ok=r['ok'],y=r['y'],status=r['status'],read=without(r['read'],('hash','reader_cpu')),
     part=without(r['part'],('cpu',))if r['part'] else None,audit=without(r['audit'],('cpu',))if r['audit'] else None)
def difference(a,b,key=''):
 if type(a)!=type(b):return key,'type',type(a).__name__,type(b).__name__
 if isinstance(a,(list,dict)):
  keys=range(len(a))if isinstance(a,list)else sorted(a)
  if len(a)!=len(b):return key,'length',len(a),len(b)
  for k in keys:
   if isinstance(a,dict)and k not in b:return key,'missing',k
   if a[k]!=b[k]or type(a[k])!=type(b[k]):
    return difference(a[k],b[k],key+'.'+str(k))
 return key,str(a)[:165],str(b)[:165]
def require(a,b,loc):
 if a!=b or sig(a)!=sig(b):raise ValueError((loc,difference(a,b)))
def compare(tag,prior=None):
 l=run_path(tag);n=0
 for b in sorted((l/'blocks').glob('*.gz')):
  for r in read(b)['records']:
   assert r['ok']
   s=r['seed'];a=read(l/r['ref'][2])
   if prior:
    from reader import Dataset
    d=Dataset('pilot');old=next(d.record(i)for i in range(len(d))if d.record(i)['seed']==s)
    require(baseline(r),baseline(old),[s,'OD1'])
    require(material_core(a),material_core(read(U/old['ref'][2])),[s,'OD1 raw'])
   p=Q/f'official/initial/{s}.gz'
   if p.exists():
    off=read(p);e=read(l/r['evidence']['path'])
    f=receipt_core(e)
    for k,v in [('search',off['w']['search_log']),('b',off['r']['b_receipts']),('c',off['r']['c_receipts'])]:
     require(f[k],receipt_core(dict(e,**{k:v}))[k],[s,k])
   n+=1
 print(tag,n,now())
if __name__=='__main__':compare(sys.argv[1],True)
