"""Retrospective attribution. Replay the common prefix, force one legal action,
then give both sides to the same controller. These data never enter model selection."""
from treeops5 import *
from statistics import fmean
PATCH="""
fn pivot5(g:&Game,net:&Net,initial:State,x:&mut Tokens){
    let config=Config2::read(x);
    let travel:u64=num(x);
    let refresh:u64=num(x);
    let n:usize=num(x);
    let mut w=Work::default();
    let mut s=initial;
    let mut ar=stream(0,travel,0);
    for i in 0..n{
        let key:u64=num(x);let path:u128=num(x);let len:usize=num(x);let fee:u64=num(x);
        assert_eq!(code10(s),key);
        let (m,c)=advance(g,s,&path.to_le_bytes()[..len],true);
        assert_eq!(c,fee);
        println!("K {i} {c}");
        s=draw(g,m,&mut w,&mut ar)
    }
    println!("R {}",write_state(s));
    if refresh>0{ar=stream(0,refresh,0)}
    let path:u128=num(x);let len:usize=num(x);
    let (m,c)=advance(g,s,&path.to_le_bytes()[..len],true);
    println!("A {c} {} {}",m.draw,write_state(m.state));
    s=draw(g,m,&mut w,&mut ar);
    let mut total=c;
    for _ in 0..96{
        if s.won(){break}
        let mut tree=Search2::new(g,s,net,config);
        tree.branch2();
        let a=tree.commit();
        total+=u64::from(a.spent);
        println!("C {} {} {} {}",a.path,a.len,a.spent,code10(s));
        s=draw(g,a.m,&mut w,&mut ar)
    }
    assert!(s.won());println!("Y {total}");
}
"""
def build_diag(tag):
    root=OUT/'math/net3';d=OUT/'math'/tag;d.mkdir(parents=True)
    lib=root/'libcombat_math_engine.rlib'
    for mod in ['online5','facts5','definitions5']:save(d/(mod+'.rs'),(root/(mod+'.rs')).read_bytes())
    src=once((root/'serve.rs').read_text('utf8'),'pub(super) fn execute(){',PATCH+'pub(super) fn execute(){')
    src=once(src,'"teach5"=>','"pivot5"=>pivot5(&g,&net,initial,&mut x),\n            "teach5"=>')
    save(d/'serve.rs',src.encode())
    cmd=compile5(d,'serve',['--cfg','full','--extern','combat_math_engine='+str(lib),'serve.rs','-o','serve.exe'])
    save(d/'meta.json',dict(sha=digest(d/'serve.exe'),cmd=cmd,src=digest(d/'serve.rs'),lib=digest(lib)))
def inspect(tag):
    if not (OUT/'math'/tag/'meta.json').exists():build_diag(tag)
    rows=[]
    lock=get('lock.json')
    with tree(tag,lock['order'][:4])as p:
        for i,arm in [(19,'M'),(27,'m')]:
            r=get('transfer/selection.gz')['normal'][i];a=get(f'transfer/plays/{i}-0.gz')
            tickets=[0]+[number('explain',r['entry'],k)for k in range(12)]
            traces={x:a['runs'][x]['T']for x in ('E',arm)}
            j=next(j for j,(q,u)in enumerate(zip(*traces.values()))if q[1:3]!=u[1:3])
            prefix=[v for b in traces['E'][:j]for v in [b[17],b[1],b[2],b[3]]]
            paid=sum(b[3]for b in traces['E'][:j]);root=None
            diag={}
            for retake in ('E',arm):
                for first in ('E',arm):
                    entry=traces[first][j]
                    replies=[]
                    for t in tickets:
                        out=request5(p,r,'pivot5',[*cfg(*lock['arms'][retake]),a['ticket'],t,j,*prefix,*entry[1:3]])
                        assert out['A'][0][0]==entry[3]
                        if root is None:root=out['R'][0]
                        assert root==out['R'][0]
                        if first==retake and t==0:assert paid+out['Y'][0][0]==a['runs'][first]['B'][0][0]
                        replies.append(out)
                    diag[retake+first]=replies
            for first in ('E',arm):
                x=compare(p,r,*lock['arms'][first],number('pivot-reprice',i),128,0,s=root)
                diag[first]=x
                assert x['T'][0][1:4]==traces[first][j][1:4]
                for choice in ('E',arm):
                    a0=traces[choice][j]
                    q=next(q for q in x['Q']if q[1:3]==a0[1:3])
                    assert min(q[18:])>=0
                    y=[z['Y'][0][0] for z in diag[first+choice]]
                    row=dict(pos=i,arm=arm,step=j,prefix=paid,retake=first,first=choice,choice=q[0],
                        path=' '.join(map(str,q[1].to_bytes(q[2],'little'))),c=q[3],direct=q[4]/1e9,final=q[5]/1e9,extra=q[11],
                        D2=q[12]/1e12,gap=q[14]/1e12,G128=fmean(q[18:]),original=y[0],fresh12=fmean(y[1:]))
                    print(row);rows.append(row)
            save(f'case/{tag}-{i}.gz',dict(r=r,lock=lock['arms'],a=a['ticket'],step=j,root=root,tickets=tickets,data=diag))
    table('PIVOT.csv',rows)
if __name__=='__main__':inspect(sys.argv[1])
