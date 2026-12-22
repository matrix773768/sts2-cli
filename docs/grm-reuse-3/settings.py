"""Protocol knobs shared by independent data, training and public workers."""
import numpy as np
BATCH=256
Q=8
PAIRS=16
LENGTHS=(1,2,4,8,16,16,24,24,24,24,24,32,32,64,64,128)
DIMS=(48,96)
STEPS=8
DOSES=(0,64,256,1024)
LEVELS=(.65,1.45,2.60)
TARGET_EPOCHS=16
def pairs(x,r):
 # Draw only from the visible prefix. Prefer changed columns. m=1 has no comparable pairs.
 n,m,h=x.shape;assert h==8
 i=r.integers(m,size=(n,PAIRS))
 j=(i+r.integers(1,max(2,m),size=i.shape))%m
 a=np.arange(n)[:,None]
 valid=x[a,i]!=x[a,j]
 col=(valid*r.random(valid.shape)).argmax(-1)
 return np.stack([i,j,col],2).astype('i2')
def reorder(x,y,p,c,r,hide):
 # Prefix already cut. Remap parent IDs after shuffling, and mask an entire task together.
 n,m=y.shape;ix=r.random((n,m)).argsort(1);a=np.arange(n)[:,None]
 orig=p[a,ix];k=c[a,ix]
 ok=(orig>=0)&(orig<m)&(~hide[:,None])
 par=np.where(ok,ix.argsort(1)[a,orig.clip(0,m-1)],-1)
 col=np.where(ok,k,-1)
 return dict(x=x[a,ix].astype('i1'),y=y[a,ix].astype('i2'),parent=par.astype('i2'),col=col.astype('i1'))
def episode_size(tier):return tier//(STEPS*BATCH)
def panel(m,mode):
 return str(mode)+'-'+str(m)
