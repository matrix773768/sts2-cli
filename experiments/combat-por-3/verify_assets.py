"""Read-only seal check, including every object in the external receipt."""
from seal import test
from pobase import *
def main():
 test();z=read(Q/'closed.json')
 items=load(z['inventory'],Q);assert len(items)==z['files']
 def verify_object(r):
  key,n,h=r;p=Q/key;assert p.stat().st_size==n and fh(p)==h,p
 with ThreadPoolExecutor(4)as pool:
  for j in range(0,len(items),4096):list(pool.map(verify_object,items[j:j+4096]))
 assert sum(n for k,n,h in items)==z['bytes']
 print('PASS',len(items),z['bytes'])
if __name__=='__main__':main()
