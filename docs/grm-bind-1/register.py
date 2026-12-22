from local import *
def register():
 assert js('base.json')['base']==protected()
 pilot=js('pilot-measured.json')
 assert pilot['records']==fh(D/'prep/pilot.gz')
 seed=os.urandom(24)
 f=D/'prep/random.key'
 if f.exists():seed=f.read_bytes()
 assert len(seed)==24
 streams=[]
 for i,s in enumerate(SEEDS):
  for l,n in enumerate(TRAIN):
   a=np.random.default_rng([s,l]).permutation(n).astype('<i4')
   assert np.array_equal(np.sort(a),np.arange(n))
   streams.append(dict(seed=s,level=l,n=n,digest=sha(a.tobytes())))
 signed('plan',dict(at=now(),tier='full',primary='B0-DH',secondary='BS-T',seeds=SEEDS,base=BASES,stage=STAGES,doses=DOSES,budget=BUDGET,arms=NN+SYM,
    primary_groups=2048,higher=512,bootstrap=5000,bootstrap_seed=933401,streams=streams,key=put(f,seed),
    files=filegroup('local.py execute.py pilot_bind.py pilot-measured.json DESIGN.md register.py base.json kit0.txt kit1.txt')|js('base.json')['kit']))
 print('registered',fh('plan.json'),safety())
if __name__=='__main__':
 with job('register'):register()
