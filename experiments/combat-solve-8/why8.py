"""Development diagnosis, list the innermost failed assertions on matched hands."""
from scope8 import *
def why(g,s,u,a,f,nf):
    c,n,t,d,opts=u.step(g,s,a)
    print('requested',a,c,n,t,d,'branches',len(opts))
    if not nf or not nf.get('board'):return
    b=nf['board']
    for w,z in opts[:600]:
        try:
            if z[0]!=g.bin(b['hand']):continue
            project8(g,z,b)
            print('matched',w)
        except Exception:
            print(traceback.format_exc()[-830:])
        print('changed',[(k,p,q)for k,(p,q) in enumerate(zip(s[3:],z[3:]))if p!=q],g.data)
        break
def main(tag,source,at):
    preflight();bind8()
    t=read(Z/f'fixture/{source}.gz')['failed'][int(at)]
    p=Probe('g3')
    try:
        with worker8(tag)as u:
            f,=p(**t['q']);g=Game8(f);s=g.init
            for j,item in enumerate(t['tape']):
                a,i=item[:2];assert compare8(g,s,u,f)[a]==i;nf,=p(actions=[i])
                if j==len(t['tape'])-1:why(g,s,u,a,f,nf)
                else:s=edge8(g,s,a,u,f['board']['hp'],nf)[0];f=nf
    finally:p.close()
if __name__=='__main__':main(*sys.argv[1:])
