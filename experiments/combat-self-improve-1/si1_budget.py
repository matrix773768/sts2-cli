"""COMBAT-SELF-IMPROVE-1: reference counts, not a launcher. Python 3.10+."""
import argparse
import json
from math import isfinite

# label, generations, paired seeds, fights per stream, final per room, dev per room, whole starts
PLANS = [('L',10,2,2560,512,64,128), ('M',8,2,2560,512,64,128),
         ('S',10,1,2560,512,64,128), ('B',8,1,2560,384,64,128),
         ('C',8,1,1280,256,32,64), ('D',4,1,1280,128,32,64)]

def counts(row):
    name,g,k,n,h,d,j=row
    assert n%1280==0 and g%2==0
    steps=n//5
    assert steps%256==0 and steps*160==8*4*n
    # Shared W collector on generation 1 and F collector shared across seeds.
    paid=n*(1+(g-1)*(k+1))
    assert paid==sum(n if t==1 else (1+k)*n for t in range(1,g+1))
    blocks=(2*g-1)*k*steps//256
    return dict(plan=name,g=g,seeds=k,n=n,per_room=[n//4,n//8,n//8],
       final_per_room=h,dev_per_room=d,whole_starts=j,
       physical_train_fights=paid,unique_train_entries=n*g,logical_fights=2*k*n*g,
       steps_per_gen=steps,steps_per_chain=steps*g,physical_256_blocks=blocks,
       # W once, shared gen1 per seed, F and S from gen2. Confirmation: W, gen1, both mid, both last.
       dev_fights=2*d*(1+k*(2*g-1)),confirm_fights=2*h*(1+5*k),
       dev_donors=4*d,confirm_donors=4*h,whole_runs=3*j)

def td(hp, frozen_value, end_hp):
    assert len(hp)==len(frozen_value)
    if not hp: return []
    value=[float(end_hp)]*len(hp)
    for i in range(len(hp)-2,-1,-1):
        value[i]=.30*frozen_value[i+1]+.70*value[i+1]
    return [h-v for h,v in zip(hp,value)]

def check():
    assert counts(PLANS[1])['physical_train_fights']==56320
    assert counts(PLANS[1])['physical_256_blocks']==60
    assert counts(PLANS[1])['confirm_fights']==11264
    assert counts(PLANS[1])['dev_fights']==3968
    assert counts(PLANS[3])['physical_train_fights']==38400
    assert td([],[],0)==[] and td([7],[1],10)==[-3]
    assert td([12],[9],0)==[12]
    assert all(abs(a-b)<1e-9 for a,b in zip(td([30,25,20],[99,18,10],5),[20.05,18.5,15]))

KEYS=['physical_train_fights','physical_256_blocks','dev_fights','confirm_fights',
      'dev_donors','confirm_donors','whole_runs']
def forecast(row,p):
    # Seconds and incremental bytes per unit, including proof and independent audit.
    def read(d,key):
        x=float(d[key])
        if not isfinite(x) or x<0: raise ValueError(key)
        return x
    def quote(key):
        a=p[key]
        return read(a,'fixed')+sum(row[k]*read(a,k) for k in KEYS)
    sec=quote('seconds')
    need=quote('bytes')
    left=36000-read(p,'elapsed_seconds')
    reserve=max(1800,read(p,'seal_seconds'))
    space=read(p,'free_bytes')-105_000_000_000
    train= row['physical_train_fights']*read(p['seconds'],'physical_train_fights')+row['physical_256_blocks']*read(p['seconds'],'physical_256_blocks')+row['dev_fights']*read(p['seconds'],'dev_fights')+row['dev_donors']*read(p['seconds'],'dev_donors')+read(p['seconds'],'fixed')
    ok=1.2*sec+reserve<=left and 1.2*need<space and 1.2*train<=left-5400
    return dict(wall_with_margin_s=round(1.2*sec+reserve,1),bytes_with_margin=round(1.2*need),fits_time_space=ok)

if __name__=='__main__':
    check()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot',help='measured local cost JSON, see task document')
    arg=parser.parse_args()
    p=None
    if arg.pilot:
        with open(arg.pilot,encoding='utf-8') as f: p=json.load(f)
    for plan in PLANS:
        r=counts(plan)
        if p is not None: r.update(forecast(r,p))
        print(json.dumps(r,ensure_ascii=False))
