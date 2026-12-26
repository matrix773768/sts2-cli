"""Conditional gold sweeps. Only the 99-gold anchors were run natively.
No acquisition/sale is being simulated. The original paired records remain
unchanged. Every root starts pre-deal with identical other public variables."""
from coinmore5 import *
def state(group,upgrade,amount):
    d='COIN-'+group+'-MyShinies'+'+'*upgrade
    z=read(J/f'stencil/paths/{d}.gz')['frame']
    assert z['board']['gold']==99
    return dict(z,board=dict(z['board'],gold=amount))
def case(group,up,amount,t):
    k=f'{group}-level{up}-gold{amount}'
    f=state(group,up,amount)
    if left()<2240:return
    assert reach5.width5(Gold(f),t,1)in (8,16)and reach5.ram()[1]>7500000000
    reach5.layer(k,f,1,t,'threshold',73600000,'threshold','coinB',2220000)
def work(j):
    setup()
    if j==0:
        case('duo',0,99,16);return
    if j==1:
        case('duo',0,99,18);return
    if j in (2,3,4,5):
        case('duo',0,{2:120,3:140,4:160,5:180}[j],15);return
    assert j in (6,7)
    for hits in range(1,14):
        up=j-6
        case('alone',up,(10 if up else 20)*hits,11)
def report():
    setup()
    out=[];data={};detail=[]
    for folder in sorted((J/'reach/threshold').iterdir()):
        group,label,coin=folder.name.split('-')
        up=int(label[5:]);amount=int(coin[4:])
        f=state(group,up,amount)
        layers=[]
        for p in sorted(folder.glob('*/result.json')):
            z=evidence5.norm(p)
            assert z['root']==sha(raw(f))and z['open']==1
            if z['signature']:assert hashfile(p.parent/read(p)['file'])==z['signature']
            layers.append(z);detail.append(z)
        b=evidence5.combine(layers)
        count=Gold(f).x[158]
        row=dict(group=group,upgrade=up,amount=amount,hits=count,**b)
        if group=='alone'and count in data:
            prior=data[count]
            for x in ['lower','upper']:assert prior[x]==row[x]
        if group=='alone':data[count]=row
        out.append(row)
    print(Counter((q['group'],q['proof'])for q in out),now())
    sheet('THRESHOLD',out);sheet('THRESHOLD-LAYERS',detail)
if __name__=='__main__':
    if sys.argv[1]=='report':report()
    else:work(int(sys.argv[1]))
