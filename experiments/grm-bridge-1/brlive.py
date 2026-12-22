from brbase import *
from brplay import produce
def live(k,n,workers):
 role='practice'if k=='pilot'else'natural'
 if k!='pilot':
  assert k=='fit' and lock('confirm')['n']==n==lock('protocol')['sizes']['natural']
 a=ids(role)[:n];assert len(a)==n
 jobs=[[role,s,h,None]for s in a for h in ARMS]
 produce(role,jobs,k,workers,n=min(32,len(jobs)),readers=2)
if __name__=='__main__':
 with job(): live(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
