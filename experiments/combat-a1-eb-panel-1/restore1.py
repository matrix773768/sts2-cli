"""Trusted-side restoration. Keep all identity and prefix material on this side."""
from roster1 import *
def disk_check():
    z=watch();assert z['free']>100*10**9 and z['ac']==1 and z['ram']>=4*10**9 and not (OUT/'hold').exists()
def load_locked(expected):
    disk_check();kit()
    f=get('freeze.json');assert expected==f['manifest']==digest(native.LOCK)
    assert f['registry']==digest(native.REG)
    reg=get('registry.json');m=get('manifest.json')
    assert m['registry']==f['registry']and len(m['rows'])==f['count']
    panel.validate(m['rows'],m['quota'])
    obs=reg['panel1']['sources']['observer']
    exe=LOG.parent/obs['path']
    assert exe.resolve()==LOG/'combat-optimal-5/run01/build/g3/lab.exe'and digest(exe)==obs['sha256']=='f49d7ec50373cf55ea61a939084fe244092029a16cf2120346df9ce621f9d9bd'
    return m,reg,exe
def trusted_entry(bundle,slot):
    m,reg,_=bundle
    row,=[r for r in m['rows']if r['slot']==slot]
    z=reg['plan'][row['index']]
    assert z==dict(index=row['index'],**remap(z['seed']))
    r=native.restore(row,m)
    assert first_frame(z,r)==(row['k'],row['enc'],row['public'])
    return r
def request(exe,r,tape=None):
    # Single request per executable. The policy never receives this control channel.
    p=r['prefix']
    query=dict(seed=p['seed'],prefix=p['prefix'],init=True)
    if tape is not None:query['actions']=tape
    env=dict(os.environ);env.pop('OPTIMAL_4',None);env.pop('OPT5_CELL',None)
    run=subprocess.run([exe,'lab'],input=orjson.dumps(query,option=orjson.OPT_SORT_KEYS)+b'\n',stdout=-1,check=True,env=env)
    frames=orjson.loads(run.stdout)
    assert frames[0]==r['frame']and frame_hash(frames[0])==r['public']
    assert len(frames)==(1 if tape is None else len(tape)+1)
    return frames
def restore(slot,expected):
    start=time.perf_counter_ns()
    bundle=load_locked(expected)
    t1=time.perf_counter_ns()
    r=trusted_entry(bundle,slot)
    t2=time.perf_counter_ns()
    request(bundle[-1],r)
    t3=time.perf_counter_ns()
    return dict(matched=True,bindings_ms=(t1-start)/1e6,record_ms=(t2-t1)/1e6,process_and_prefix_ms=(t3-t2)/1e6,
                total_ms=(t3-start)/1e6)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('slot')
    parser.add_argument('--manifest-sha256',default=None)
    args=parser.parse_args()
    pin=args.manifest_sha256 or read(DOC/'PANEL.json')['manifest']
    print(json.dumps(restore(args.slot,pin)))
