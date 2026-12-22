"""Same width, same sampling stream, hidden property names replaced by induced role symbols."""
from flat import *
from induce import *
EXTRA=['induce.py','course.py']
class Net(Flat):
    def __init__(self):
        super().__init__()
        self.act=nn.Embedding(NUM+4,48)
        self.out=nn.Linear(self.dim,NUM+4)
        self.keys={}
        self.register_buffer('dictionary',torch.full((22,WIDTH),-1,dtype=torch.int64))
    def install(self,keys):
        self.keys=dict(keys)
        for k,v in keys.items():
            self.dictionary[k,:len(v)]=torch.as_tensor(v,device=self.dictionary.device)
    def generate(self,qs,signals):
        packed=super().generate([mask_roles(q)for q in qs],signals)
        if not self.keys:
            self.keys={i:tuple(t for t in row if t>=0)for i,row in enumerate(self.dictionary.tolist())if row[0]>=0}
        def decode(z):
            return tuple(i-1 if i>NUM else i if i<NUM else NUM+20 for i in z)
        return [expand(self.keys,q,decode(z)) for q,z in zip(qs,packed)]
def prepare(net,rows):
    keys=lexicon([r[1:]for r in rows if r[0]==0])
    net.install(keys)
    out=[]
    for j,q,s,v in rows:
        cp=compress(keys,q,v)
        assert expand(keys,q,cp)==v
        out.append((j,mask_roles(q),s,tuple(i+1 if i>=NUM else i for i in cp)))
    return out
