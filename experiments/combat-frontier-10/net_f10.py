"""Shared candidate scorer with explicit side-channel masks and a NumPy inference reader."""
from encode_f10 import *
from lab10 import *
SIDES={'N0':0,'N1':7,'NQ':21,'N2':129}
def canonical(s):return np.array(s,dtype=np.float32)
def perturb(x,mode):
    z=x.copy()
    if mode=='clear':z[:,661:]=0
    if mode=='mask':z[:,675:]=0
    if mode in ['reverse','target','supply','demand','swap']:
        s=z[:,675:].reshape(-1,4,27)
        if mode=='reverse':s[:]=s[:,::-1].copy()
        if mode=='target':
            for i in (1,3,9,11,19):s[:,:,[i,i+1]]=s[:,:,[i+1,i]]
        if mode=='supply':s[:,:,[13,14,15,16,17,18,22,24,25]]=0
        if mode=='demand':s[:,:,[1,2,3,4,5,6,9,10,11,12,19,20]]=0
        if mode=='swap':
            for bits in set(tuple(r)for r in z[:,654:656]):
                a=np.flatnonzero(np.all(z[:,654:656]==bits,axis=1))
                if len(a)>1:s[a]=s[np.roll(a,1)]
    return z
def choose(words,values):
    assert len(words)==len(values) and np.isfinite(values).all()
    return min(range(len(words)),key=lambda i:(-round(float(values[i]),5),tuple(words[i])))
def predict(w,x):
    z=np.clip(x*w['scale'],-5,5)
    def dense(a,k):return a@w[k+'.weight'].T+w[k+'.bias']
    def act(z):return z/(1+np.exp(-np.clip(z,-40,40)))
    base=act(dense(z[:,:654],'base'))
    ctx=act(dense(z[:,654:675],'value'))
    series=act(dense(z[:,675:].reshape(len(z),4,27),'time')).reshape(len(z),32)
    vector=np.concatenate((base,ctx,series,z[:,:14],z[:,654:661]),axis=1)
    merged=act(dense(vector,'combine'))
    return (dense(merged,'head')[:,0]+dense(np.concatenate((z[:,:14],z[:,654:661]),axis=1),'linear')[:,0])*10
class Model:
    def __init__(self,key,record,version=VERSION,target=TARGET):
        path=H/'models'/(key+'.npz')
        if record['key']!=key or record['version']!=version or record['target']!=target or digest(path)!=record['sha']:
            raise ValueError('incompatible model')
        with np.load(path,allow_pickle=False)as reader:self.w={k:reader[k]for k in reader.files}
        self.arm=key.split('_')[0]
        assert np.all(self.w['scale'][654+SIDES[self.arm]:]==0)
    def __call__(self,x):return predict(self.w,x)
def test(y,words,v):
    return abs(float(v[choose(words,y)])-float(np.max(v)))
