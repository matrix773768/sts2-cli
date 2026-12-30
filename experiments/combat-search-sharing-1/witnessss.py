"""Replay one-turn certificates with an explicit charge for each new edge.
Every chance law is normalized separately. No hidden edge is a menu item."""
from envss import *
from collections import defaultdict
def board(row):
    children=defaultdict(dict)
    codes={}
    paths={0:()}
    moves={0:()}
    full=[]
    for i,(parent,index,token,order,kind,paid,hp)in enumerate(row.get('rows',[]),1):
        assert parent<i and token not in children[parent]
        assert (parent,index)not in codes
        codes[parent,index]=token
        children[parent][token]=(index,order,i,kind,paid)
        paths[i]=paths[parent]+(token,)
        moves[i]=moves[parent]+(index,)
        if kind in ('safe','win')and paid==0:
            assert hp>0
            full.append((paths[i],moves[i],kind))
    return children,codes,full
def discovery(g):
    if not g[2]:return ()
    return min(g[2],key=lambda a:(a[2]!='win',len(a[0]),a[1]))[0]

class Trial:
    """The searcher sees only the offered token, rating, and local index.
    open() reveals and charges one edge. Success is a real, zero-paid witness."""
    def __init__(self,g,max_steps):
        self.__g,self.__codes=g[:2]
        self.cap=max_steps;self.visited={};self.won=False;self.certificate=()
        self.failed='none';self.orders=0;self.binds=0
    def legal(self,id):
        self.orders+=1
        return [(tok,a,b)for tok,(a,b,*_)in self.__g[id].items()]
    def open(self,x,h):
        key=(x,h)
        assert not self.won
        if key not in self.visited:
            if len(self.visited)>=self.cap:return None
            self.visited[key]=self.__g[x][h][2:]
        child,status,paid=self.visited[key]
        if paid==0 and status in ('safe','win'):
            self.won=True;self.certificate=key
        return child,status,paid
    def attempt(self,path,native=False):
        x=0
        for step in path:
            self.binds+=1
            tok=self.__codes.get((x,step))if native else step
            if tok not in self.__g[x]:return 'missing'
            y=self.open(x,tok)
            if y is None:return 'cap'
            x,m,p=y
            if m in ('dead','random','draw','choice','boundary'):return m
            if p:return 'paid'
            if m!='next':return m
        return 'end'
    def independent(self,x=0):
        for tok,i,rate in sorted(self.legal(x),key=lambda a:(-a[2],a[1])):
            v=self.open(x,tok)
            if v is None or self.won:return
            child,status,paid=v
            if not paid and status=='next':
                self.independent(child)
                if self.won:return
    def execute(self,route,menu):
        if route:self.failed=self.attempt(route)
        if not self.won:
            for q in sorted(menu,key=lambda k:k[2]):
                self.attempt(q[0],True)
                if self.won:break
        if not self.won:self.independent()
        return int(self.won)
def run(label):
    rows=[];capture=[]
    for f in sorted((OUT/'barrier'/label).glob('*.gz')):
        x=read(f);r=x['r']
        g=OUT/'grid'/x['grid']/f.name
        assert digest(g)==x['hash']
        old={q['j']:q for q in read(g)['data']['arms']}
        for a in x['arms']:
            z=old[a['j']]['rows']
            cells=a['rows'];assert a['full']and abs(sum(p[2]for p in cells)-1.)<1e-9
            src=next(i for i,e in enumerate(cells)if e[1]+1e-12>=.5)
            base=cells[src][-1];lib=discovery(board(base))
            costs=[1,4,8,16,32]
            summary=[]
            for cap in costs:
                summary.append(dict(key=r['key'],donor=r['donor'],cell=r['cell'],j=a['j'],source=src,
                    trigger=int(bool(lib)),len=len(lib),source_calls=len(base.get('rows',[])),cap=cap,cells=len(cells),
                    eligible=0.,safe=0.,kill=0.,prior=0.,hint=0.,exists=0.,legal_miss=0.,unsafe=0.,
                    direct=0.,reuse=0.,better=0.,worse=0.,wins=0.,losses=0.,exact=0,calls=0,calls_reuse=0,
                    refused=0.,new=0.,budget=0.,dead=0.,hidden=0.,bounces=0,n_rebind=0,count=0))
            for i,e in enumerate(cells):
                l,h,w,q,b=e
                if src==i or b['terminal']:continue
                graph=board(b)
                menu=z[i][-1]['menu']
                oldpaths={tuple(v[0])for v in menu}
                seen=any(v[1]in oldpaths for v in graph[2])
                viable=bool(graph[2])
                if lib:
                    result=Trial(graph,999).attempt(lib)
                    if result in ('safe','win'):assert viable
                else:result='none'
                passed=result in ('safe','win')
                if lib and len(lib)>1:
                    capture.append(dict(key=r['key'],donor=r['donor'],cell=r['cell'],j=a['j'],src=src,target=i,
                        path=list(lib),result=result,source=base['pub'],destination=b['pub'],p=w,
                        other=discovery(graph),prior=int(seen),capable=int(viable)))
                for rec in summary:
                    t=rec['cap']
                    plain=Trial(graph,t);hint=Trial(graph,t)
                    dx=plain.execute((),menu);dy=hint.execute(lib,menu)
                    assert dx<=viable and dy<=viable and len(plain.visited)<=t and len(hint.visited)<=t
                    if not lib:assert dx==dy and plain.visited==hint.visited
                    rec['eligible']+=w;rec['safe']+=w*viable;rec['prior']+=w*seen
                    rec['kill']+=w*any(v[2]=='win'for v in graph[2])
                    rec['exact']+=len(b['rows']);rec['calls']+=len(plain.visited)
                    rec['calls_reuse']+=len(hint.visited);rec['count']+=1
                    rec['bounces']+=hint.orders;rec['n_rebind']+=hint.binds
                    rec['hint']+=w*passed;rec['exists']+=w*bool(lib)
                    rec['legal_miss']+=w*(result=='missing')
                    rec['hidden']+=w*(result in ('choice','random','boundary','draw'))
                    rec['unsafe']+=w*(result=='paid');rec['dead']+=w*(result=='dead')
                    rec['new']+=w*(passed and not seen)
                    rec['direct']+=w*dx;rec['reuse']+=w*dy
                    rec['better']+=w*(dy>dx);rec['worse']+=w*(dy<dx)
                    rec['wins']+=w*(dy>dx and not seen);rec['losses']+=w*(dy<dx and not seen)
                    rec['refused']+=w*(hint.failed=='missing')
                    rec['budget']+=w*(hint.failed=='cap')
            rows.extend(summary)
    info(len(rows),len(capture),save(f'score/{label}-witness.gz',orjson.dumps(dict(rows=rows,examples=capture))))
    for cap in costs:
        bits=[r for r in rows if r['cap']==cap]
        info(label,cap,len(bits),[round(sum(y[k]for y in bits),4) for k in
          ('eligible','safe','kill','prior','hint','new','direct','reuse','better','worse','calls','calls_reuse','exact','source_calls')])
if __name__=='__main__':run(sys.argv[1])
