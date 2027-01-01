"""Price changes caused by reopening the next revealed hand on a fixed grid."""
from hub7 import *
from gap7 import raw_est
import math
def make():
    desc=get(H/'RESPONSE.json')
    out=[]
    for q in read('RESPONSE'):
        if q['first']!='1':continue
        j=int(q['j']);id=q['id']
        a,b=[get(W/'adaptive'/mode/(id+'.gz'))['result']['world']for mode in (desc['control'],desc['primary'])]
        u,v=[next(l for l in w['search_log']if l['step']==j)for w in [a,b]]
        assert a['tape'][:j]==b['tape'][:j]
        assert u['options']==v['options']and u.get('scores')==v.get('scores')
        p=u['f6'];z=v['f6']
        assert p['pick']==int(q['hold'])and z['pick']==int(q['current'])
        r=ident(id,('dev',))
        w=dict(index=len(out),id=id,cell=r['cell'],j=j,prefix=b['tape'][:j],scope='first',turn=v['turn'],
               words=[p['commit'],z['commit']],tags=[t['offer']['kinds'][t['pick']]for t in (p,z)],
               arms=[desc['control'],desc['primary']])
        out.append(w)
    assert len(out)==len(set(r['id']for r in out))==22
    log(H/'crossPairs.json',dict(group='hard',rows=out))
    stamp('REVEAL',dict(signal='Disjoint action selection and grading inside a conditional hand, gate off. Independent donor validation still untouched.',
         scope='First real commitment changes, before using any HP as a filter; offline conditional family 48, 128 x Wave0. Matched uniform in 5 internal streams launching separately.',
         contrast='C improves a downstream first action. Pooled pricing shares root menu, paired worlds and network. No behavioral claim from more optimistic absolute price.'),
         extra=[H/'build/rung1/pin.json',H/'RESPONSE.json',D/'RESPONSE.csv',H/'jobs/tryK.json',H/'crossPairs.json'],
         modules=['ladder7.py','look7.rs','pathway7.py','reveal7.py','branch7.py'])
def check():
    data=get(H/'crossPairs.json')['rows']
    assert get(H/'jobs/checkcrossPrice.json')['states']['samples']==128*len(data)*2
    result=[]
    for a in data:
        d,n=raw_est(a['index'],'crossPrice')
        x=st.fmean(d);s=st.stdev(d)/math.sqrt(len(d))
        natural=next(r for r in read('RESPONSE')if r['id']==a['id']and r['first']=='1')
        result.append(dict(id=a['id'],j=a['j'],hold='.'.join(map(str,a['words'][0])),
            cross='.'.join(map(str,a['words'][1])),priorChoiceRepriced=natural['basePrice'],updatedHP=natural['selectedPrice'],
            estimate=x,se=s,n=len(d),seconds=n/1.e9,up=x>1.96*s+1.e-6,down=x< -1.96*s-1.e-6,real=int(natural['natural'])))
    table('CROSS',result)
    print('pairs',len(result),st.fmean(x['estimate']for x in result),
        sum(r['up']for r in result),sum(r['down']for r in result),sum(r['real']for r in result))
if __name__=='__main__':make()if sys.argv[1]=='make'else check()
