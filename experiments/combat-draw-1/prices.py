from panel import Host,roots
from compileD import *
def build(tag):
    v=get_inputs()
    v['replay.rs']=(HOME/'replay.rs').read_text()
    v['tree9.rs']=once(once(v['tree9.rs'],'mod e58;','mod e58;mod replay;'),
        'if q["ledger"].is_array()', 'if q["reprice"].is_array(){return replay::price(q)} if q["ledger"].is_array()')
    compile_bin(tag,v)
def sanity(tag):
    with closing(Host(tag))as h:
        for j,(r,q)in enumerate(roots('pilot')):
            s=get('probe/'+r['key']+'.gz')['s']
            z=dict(reprice=[a[0]for a in s['prices']],n=3 if j<6 else 0,tickets=50176+j)
            y=h.ask(**q,**z)
            assert 'items'in y and h.ask(**q,**z,audit_salt=8851)==y,(r['key'],y.get('gap'))
            save('smoke/'+tag+'/'+r['key']+'.gz',orjson.dumps(y))
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    else:sanity(sys.argv[2])
