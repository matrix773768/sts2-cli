from schedule import *
def extend():
 dose=read(X/'increase.json');assert fh(X/'increase.json')==fh(Q/'increase.json')
 i=dose['nextId'];tags=dose['priorTags'];have=dose['initialVerified']
 while have<dose['trainRoots']:
  tag='T'+str(len(tags));n=2112 if i==dose['nextId']else 64
  have+=samples(tag,'l2','train',i,n,8,'mix')
  tags.append(tag);i+=n
  print(now(),'roots',have,'worlds',i,flush=True)
  assert i<=8192
 if not (Q/'fit/extended/price.json').exists():helper('larger','extended',dose['trainRoots'],*tags)
if __name__=='__main__':extend()
