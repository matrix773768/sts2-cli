from base2 import *
if __name__=='__main__':
 with job():
  assert snap()==read(X/'baseline.json')
  put(U/'start.json',dict(clock=CLOCK,streams=fh(X/'streams.json'),head=HEAD,physical=lock('streams')['original']))
