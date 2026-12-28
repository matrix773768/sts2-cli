from native5 import *
def verify():
    p=start('tap2');c=Counter()
    for k in range(20):
        old=get(f's0/{k}.gz')
        v=ask(p,old['request'])
        for r0,r1 in zip(old['response']['rows'],v['rows'],strict=True):
            r0.pop('ns',None);r1.pop('ns',None)
            for z in r1.get('rows',[]):
                m=z.pop('mem')
                if m and z['kind']=='draw':c[str(m['owed'])]+=1
                c[z['kind']]+=1
            assert r0==r1
    assert close(p)==0
    print(c)
    save('tap-test.json',c)
if __name__=='__main__':verify()
