from service1 import *
def main():
    safe();p=Z/'pilot'
    assert read(p/'checked.json')['summary']['full']==224
    plan=[]
    for b,n in [(128,512),(64,256),(32,128),(32,64),(16,64)]:
        jobs=dict(restore=55+.022*108*b,roll=50+.205*112*b,check=45+.072*112*b,
            train=45+.024*112*b+6.5*9*b/16,donors=80+2*24*b,arena=50+.101*160*b,
            natural=55+1.02*n*3,reverse=58,cold=105,orders=30)
        plan.append(dict(blocks=b,runs=n,seconds=jobs,guarded=1.25*sum(jobs.values())))
    left=(STOP-now()).total_seconds()
    print(left,[r['guarded'] for r in plan],flush=True)
    assert plan[-1]['guarded']<left<plan[-2]['guarded'] and free()>110e9
    d=registry();frame=obj(Z/'frame.json.gz')
    names=['hub','service1','entry1','policy1','train1','rp_roll1','rp_train1','rp_scan1','rp_trip1','rp_roster1','rp_ring1','rp_lock1']
    v=dict(salt=SALT,seeds=TRAIN,blocks=16,steps=256,supply=384,rooms=128,runs=64,created=now().isoformat(),
        preflight=[pin(Z/x) for x in ('registry.json.gz','frame.json.gz','prior.json','build.json','pilot/roll.json','pilot/checked.json','pilot/trained.json','pilot/donor.json.gz','pilot/arena.json','pilot/natural.json.gz')],
        forecast=plan,remaining=left,free=free(),space_allowance=5000000000,stop=STOP.isoformat(),
        code={k+'.py':sha(D1/(k+'.py')) for k in names},confirm=sig(d['roles']['confirm'][:384]),natural=sig(d['roles']['natural'][:64]),
        production=sig(frame[216:1944]),target='E-G',bootstrap=[26121891,20000],natural_seed=TRAIN[0],
        schedules='CE1-world-v1, execution, confirm, order, dispatch, trip, learn; 4 per room by reverse hash')
    r=stable(Z/'lock.json',v);print(r);emit('lock.json',dict(v,receipt=r))
if __name__=='__main__':main()
