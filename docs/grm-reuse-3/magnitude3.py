"""After seal only. Descriptive baselines for signed, absolute and interaction magnitude."""
from base import *
def run():
 sub=codecheck('submission');pos=path('outputs/analysis','R-24')
 assert fh(pos)==sub['qa'][pos.stem]
 z=load(pos);v=load(path('generic-private','analysis'));f=v['formula'][:,0];y=v['truth'].astype('f8')
 out=[]
 for label,pred,actual in [('delta',z['delta'],y[:,:,4:6]),('amplitude',z['amp'],abs(y[:,:,4:6])),('joint',z['joint'],y[:,:,6])]:
  for group in ['all',0,1,2,3,4]:
   mask=np.ones(len(f),bool)if group=='all'else f==group
   truth=actual[mask];den=abs(truth).mean()
   for i,arm in enumerate('FG'):
    x=pred[i::2,mask];diff=abs(x-truth)
    energy=truth!=0
    frac=energy.mean()
    out.append(dict(target=label,arm=arm,group=group,n=truth.size,events=energy.sum(),fraction=frac,zero_mae=den,mae=diff.mean(),ratio=diff.mean()/den,
     event_zero=abs(truth[energy]).mean(),event_pred=diff[:,energy].mean(),inactive_pred=diff[:,~energy].mean(),
     better=(diff<abs(truth)).mean(),worse=(diff>abs(truth)).mean()))
 table('magnitude-reference',out)
 print('R24',len(out))
if __name__=='__main__':
 with job('absolute-reference'):run()
