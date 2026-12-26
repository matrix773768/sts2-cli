"""Read-only single-case reproduction. No writes to an existing run."""
from run3s import *
import io
def replay(name):
    if name=='recount':
        from recount3s import recount
        recount(False);return
    if name.startswith('card='):
        from convert3s import verify_source,convert
        verify_source()
        print(*convert(name[5:]),sep='\n');return
    from cold3s import locked,actual,Host,Dual,U3,audit,read,Z3s
    rows=locked()
    i=int(name[1:])-1
    assert 0<=i<len(rows)and name==f'T{i+1:02d}'
    r=rows[i];x=actual([r])[r['entry']]
    lab=Host();u=U3('prod');w=Dual('final')
    try:
        v=audit(r,x,lab,u,w)
        assert v==read(Z3s/f"cold/{r['rank']}.gz")
        print(name,r['room'],r['enc'],r['unlock'],v['refs']['D']['loss'],len(v['events']),len(v['sides']),'verified')
    finally:lab.close();u.close();w.close()
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='worker':
        assert sys.stdin.buffer.readline()==b'GO\n';replay(sys.argv[2])
    else:
        watch=Watch([home,root],budget,io.StringIO())
        watch.check('start');job=Tree()
        try:
            p=subprocess.Popen([sys.executable,'-B','-X','utf8',__file__,'worker',sys.argv[1]],stdin=-1)
            job.gated(p);watch.check('dispatch',job,p);p.stdin.write(b'GO\n');p.stdin.close()
            while True:
                try:p.wait(timeout=.9);break
                except subprocess.TimeoutExpired:watch.check('tick',job)
            watch.check('end',job);assert p.returncode==0
        finally:job.close()
