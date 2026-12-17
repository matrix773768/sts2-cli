"""Fixed shape FP32 forward/backward graph. Keep the original norm check and AdamW step eager."""
from lab13b import *
from risk12 import mean,objective,CFG,torch,update
class Replay:
    def __init__(self,net,opt,data):
        self.net,self.opt,self.data=net,opt,data
        self.graph=None
    def __call__(self,rows,step):
        if step<8:return update(self.net,self.opt,self.data,rows,True)
        if self.graph is None:
            self.net.train()
            pack,truth,scale=self.data
            self.static=rows.clone()
            self.graph=torch.cuda.CUDAGraph()
            self.opt.zero_grad(set_to_none=True)
            with torch.cuda.graph(self.graph):
                idx=(4*self.static[:,None]+torch.arange(4,device=self.static.device)).flatten()
                val=mean(self.net,pack,idx).view(-1,4)
                loss,a,b=objective((val-truth[self.static])/scale[self.static],True)
                loss.backward()
                self.obj=torch.stack([loss.detach(),a.detach(),b.detach()])
        self.static.copy_(rows)
        self.graph.replay()
        grad=torch.nn.utils.clip_grad_norm_(self.net.parameters(),CFG['clip'],error_if_nonfinite=True,foreach=True)
        self.opt.step()
        return torch.cat([self.obj,grad.detach().reshape(1)])
