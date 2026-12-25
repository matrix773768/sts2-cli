from pair4 import *
from duet4 import *
from stream4 import avail
def packed(tag):
    q=source4('b'+tag[1:]).replace('cache:HashMap<(G,B,u8),Both>', 'data:Vec<Vec<Both>>,cache:HashMap<(G,B,u8),u32>').replace('Self{a,nd,base','Self{data:Vec::new(),a,nd,base')
    q=q.replace('self.hit+=1;return v','self.hit+=1;return self.data[(v>>13)as usize][(v&8191)as usize]')
    return q.replace('self.cache.insert((g,b,t),val);val','''let index=self.cache.len();assert!(index<16000000);
    if index&8191==0{self.data.push(Vec::with_capacity(8192))}
    self.data.last_mut().unwrap().push(val);
    assert!(self.cache.insert((g,b,t),index as u32).is_none());val''')
def create_slab(tag):
    f=K/f'build/{tag}.rs';put(f,packed(tag).encode())
    compile_fast(tag,str(f.with_suffix('')))
class Flat(Both):
    def __init__(self,a,t):
        self.a=a;self.t=t;self.new=True
        self.tag='s'+btag(a,t)[1:]
        self.p=subprocess.Popen([K/'build'/self.tag/'dp.exe'],stdin=-1,stdout=-1)
def final(i,a,y,recheck=False):
    f=K/f"review/{cell(i,a)}/d{y['t']:02}.json"
    if f.exists() and not recheck:return
    z=Flat(a,y['t']);st=tick(z.p);seen={}
    for g in roots(i):
        w,m,stats=z.go(g,deck(a))
        assert w==y['v'][rid(g)][:2],(i,a,y['t'],g,w,y['v'][rid(g)])
        seen[rid(g)]=w
    res=elapsed(st,z.p);z.close()
    rec=dict(v=seen,engine=z.tag,stats=stats,t=y['t'],parent=sha(raw(y)),**res)
    # The forced-policy/independent-lower path and the unpruned double
    # reader have different timing and counter receipts for identical values.
    if f.exists():
        prior=read(f)
        assert all(prior[k]==rec[k]for k in ('v','t','parent'))
        put(K/'double'/cell(i,a)/f.name,dict(rec,prior=hashfile(f)))
    else:put(f,rec)
    print(cell(i,a),y['t'],stats[-1],round(res['wall']/1e9,2),round(res['peak']/1e6),now(),flush=True)
def active_results(i,a):
    p=curve(i,a)
    if (p/'stop.json').exists():return loadpath(i,a)[-1]
def queued(j,m):
    tag=0
    while True:
        todo=[]
        for i,a in [(7,a)for a in g2]+[(19,a)for a in g2]+[(7,a)for a in g4 if a not in g2]:
            if (a+i)%m!=j:continue
            y=active_results(i,a)
            if y and not(K/f"review/{cell(i,a)}/d{y['t']:02}.json").exists():todo.append((i,a,y))
        if not todo:
            tag+=1
            if tag>=25:return
            time.sleep(12);continue
        tag=0
        i,a,y=min(todo,key=lambda r:r[2]['stats'][9])
        est=y['stats'][9]*(int(btag(a,y['t'])[1:])*16+80)*1.9
        if avail()<1.8e9+est:time.sleep(9);continue
        print('start',i,a,round(avail()/1e6),round(est/1e6),now(),flush=True)
        final(i,a,y)
if __name__=='__main__':
    if sys.argv[1]=='build':
        for tag in ('s8','s12','s16','s24'):create_slab(tag)
    else:queued(*map(int,sys.argv[1:]))
