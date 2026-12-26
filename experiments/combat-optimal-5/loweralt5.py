from attaincheck5 import *
def repeat(k):
    h,t,_=DESIGN[k]
    d=A/str(k)/f'{h}-{t}'
    z=read(d/'recheck.json')
    if 'value'in z:
        print(k,z['value'],now());return
    assert left()>3860
    q=floor5.evaluate(real(k),h,0,3610000,187000000,'m40b')
    if 'value'in q:assert q['value']==read(d/'summary.json')['lo']
    store(d/'recheckB.json',q)
    print(k,q.get('value'),q.get('stop'),q['wall']/1e9,now(),flush=True)
if __name__=='__main__':repeat(int(sys.argv[1]))
