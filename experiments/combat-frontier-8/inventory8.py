"""Exercise the shared one-card reveal kernel with an explicit in-flight card."""
from bridge8 import *
def check():
    tick('stock',True)
    deck=ex.tokens(0x11124);ref=ex.Table(deck,8)
    def subs(text):return sorted({''.join(p)for n in range(len(text)+1)for p in itertools.combinations(text,n)})
    def pack(text):return w.pack([int(i)-1 for i in text])
    todo=[];queries=[];c=Counter()
    for b in subs(deck):
        for t in ['']+sorted(set(b)):
            rest=ex.remove(deck,b)
            for h in subs(rest):
                if len(h)>5:continue
                discard=ex.remove(rest,h)
                for kind in '45':
                    if kind not in h:continue
                    active=b or discard
                    q=w.line(w.PIN,[(1,0,0,0,0)],(41,0),pack(active),pack(active),
                      top=[int(k)-1 for k in t],mode='deal',extra=[1])
                    queries.append(q)
                    todo.append((h,b,t,kind))
                    c.update(draw=1,top=int(bool(t)),refill=int(not b and bool(discard)),dry=int(not active))
    data=parse(''.join(queries));assert len(data)==len(todo)
    for (h,b,t,k),group in zip(todo,data):
        out,den=ref.transition(h,b,t,2,0,int(k))
        oracle=Counter()
        for nh,nb,nt,e,d,m in out:oracle[nh,nb]+=m/den
        got=Counter()
        for x in group:
            _,plus,left,r,bot,p=x.split()
            assert r==bot=='0'
            got[ex.order(ex.remove(h,k)+textbag(int(plus))),textbag(int(left))]+=float(p)
        assert got==oracle
    log(D/'ACTIVE.json',c);print(c)
if __name__=='__main__':check()
