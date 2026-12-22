"""Separate pool-label server. No holdout, no ranking. Only accepted one-at-a-time requests produce labels."""
from common import *
def main(c):
 assert c in names('active')or c==names('pilot')[2]+'-a'
 z=load(path('oracle',c))
 seen=defaultdict(set)
 for line in sys.stdin:
  if line.strip()=='END':break
  i,h,j=map(int,line.split())
  assert 0<=i<len(z['id']) and h in (0,1) and 0<=j<32
  row=seen[i,h]
  assert len(row)<12 and j not in row
  row.add(j)
  print(int(z['results'][i,j]),flush=True)
 assert len(seen)==2*len(z['id'])and set(map(len,seen.values()))=={12}
if __name__=='__main__':main(sys.argv[1])
