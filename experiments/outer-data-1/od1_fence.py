"""DATA-only verification product. Publish no seed list, roles, blind lookups or labels."""
from foundation import *
import numpy as np
BITS=2**28
def indices(n):
 d=np.asarray(n,dtype=np.uint64);a=[]
 for key in [513773,679843,1282133,1702567,7010231]:
  v=d+key;v=(v^(v>>30))*np.uint64(0xbf58476d1ce4e5b9);v=(v^(v>>27))*np.uint64(0x94d049bb133111eb);v^=v>>31
  a.append((v&(BITS-1)).astype(np.int32))
 return a
def occupied(reg,items):
 return np.logical_and.reduce([reg[h] for h in indices(items)])
def publish():
 import reserve
 verify_pins();reg,files=reserve.manual()
 s=read(U/'streams.json');assert files==s['inputs']and len(reg)==s['before']
 reserve.verify(load(s['pool']),reg)
 assert len(reg)==s['after']
 bitset=np.zeros(BITS,dtype=np.uint8)
 ids=np.fromiter(reg,dtype=np.uint64);del reg
 for start in range(0,len(ids),200000):
  for loc in indices(ids[start:start+200000]):bitset[loc]=1
 for start in range(0,len(ids),200000):assert occupied(bitset,ids[start:start+200000]).all()
 safe();path=X/'tmp/occupied.bits'
 put(path,np.packbits(bitset).tobytes());assert np.array_equal(np.unpackbits(np.fromfile(path,np.uint8)),bitset)
 put(X/'live/occupancy.json',dict(file=bind(path,X),schema='anonymous-occupied-v1',covered=len(ids),bits=BITS,implementation=fh(HERE/'od1_fence.py'),streams=fh(U/'streams.json'),commitment=s['blindXL1'],falseNegative=0))
 print(len(ids),now())
if __name__=='__main__':publish()
