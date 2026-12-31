"""Keep the two open counterfactuals as intervals. No credit for ambiguous action gains."""
import gaps as g
from lab import *
def evaluate():
    source=g.current
    items=[]
    def conservative(i,a):
        for line in source(i,a):
            vals=list(line)
            for j in (11,12,13):
                q=vals[j]
                if q and q[0]!=q[1]:
                    assert line[1] in ('P','M21')and j!=12 and F(q[0])<F(q[1])
                    if j==11:
                        items.append(dict(i=i,a=a,master=line[0],arm=line[1],segment=line[2],lo=q[0],hi=q[1],width=float(F(q[1])-F(q[0]))))
                    vals[j]=[q[1]]*2
            yield tuple(vals)
    g.current=conservative
    g.compute(True)
    assert len(items)==2
    save(D/'NEW-BOUNDS.csv',items)
    print(items)
if __name__=='__main__':evaluate()
