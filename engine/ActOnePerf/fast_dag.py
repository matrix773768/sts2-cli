"""Identical module parameters; unbind all DAG layers once for joint gradient assembly."""
from network import Value,torch,F,D

class UnboundDAG(Value):
    def forward(self,t,n,g,mp,adj,res,boss,moves,phase,profile=None):
        x=self.tokens(t).sum(2)*0.4+self.numeric(n)
        q,k,v=self.message(x).chunk(3,-1)
        mask=g==3
        def read(q,k,v):
            weights=(q@k.transpose(1,2)*D**-0.5).masked_fill(mask[:,None],-1e4).softmax(-1)
            return weights@v
        z=x+torch.tanh(self.mix(torch.cat([x,read(q,k,v)],-1)))
        group=F.one_hot(g.long(),4)[:,:,:3].to(z.dtype).transpose(1,2)
        count=group.sum(2);sums=group@z
        build=torch.cat([(sums/10).flatten(1),(sums/count.clamp_min(1)[:,:,None]).flatten(1),count/10],1)
        goal=self.tokens(boss)+self.goal(moves)
        goalread=read(goal[:,None],self.keys(z),z).squeeze(1)
        zb=torch.tanh(self.boss_read(torch.cat([goal,goalread,res],1)))
        B,L,W,_=mp.shape;rooms=mp.flatten(1,2);r=self.room(rooms[:,:,0].long())
        ph=self.tokens(phase)
        ctx=torch.cat([zb,ph,res],1)[:,None].expand(-1,L*W,-1)
        nq=torch.tanh(self.query(torch.cat([r,rooms[:,:,1:4],ctx],2)))
        cv=read(nq,self.node_key(z),z)
        node=self.node(torch.cat([nq,cv,zb[:,None].expand_as(cv)],2)).reshape(B,L,W,D)
        m=torch.zeros_like(node[:,0])
        for layer, edges in zip(reversed(node.unbind(1)), reversed(adj.unbind(1))):
            m=torch.tanh(layer+self.successor(edges@m))
        roots=mp[:,0,:,6:7]
        zm=(roots*m).sum(1)/roots.sum(1).clamp_min(1)
        logit=self.head(torch.cat([build,zb,zm,ph,res],1)).flatten()
        return logit
