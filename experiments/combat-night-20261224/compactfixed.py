"""Same FULL exchange, with at most one uncompressed arm ticket owned by the producer.
Record type, canonical JSON, schedule, donor checkpoint and identity are unchanged.
Atomic at donor granularity. Lost work is never treated as measured throughput."""
from nightfixed import *
import nightfixed as fix
import io
def publish(file,blob):
    # put() checks the resolved directory and fsyncs this *already* compressed byte string.
    assert not file.exists() and file.suffix=='.gz' and not file.is_symlink()
    pending=file.with_name(file.name+f'.{os.getpid()}.{time.time_ns()}.pending')
    digest=put(pending,blob)
    assert fh(pending)==digest and file.resolve().parent==pending.resolve().parent
    pending.rename(file)
    return digest
def tail(master,service,slot,source):
    return b'],'+raw(dict(master=master,service=service,slot=slot,source=source))[1:]
def generate(job):
    m,x,assignments=job
    config,folder=fix.config,fix.folder
    assert not (HOME/'stop.json').exists()
    start=clock();guard(500e6)
    a=xp.getdata(x)
    assert canon(a['seed'])['master']==m
    originals={};seen=None;executed=0;ready=[]
    for row,arms in sorted(assignments,key=lambda r:int(r[0]['j'])):
        j=int(row['j']);rank=int(row['rank'])
        rr=xp.bound(m,x,j,a)
        assert all(row[k]==v for k,v in rr.items())
        b=poentry.encounter(a,j)
        entry=row['entry_key'];key=config['contracts']
        originals[entry]=dict(prefix=sig(b['prefix']),seed=b['seed'],donor_win=b['expected']['win'],steps=len(b['prefix']),arrival=b['public']['hp'],
            public=sig(b['public']),hp=b['entry'],j=j,boss=b['boss'],floor=b['floor'],ref=row['source_ref'],marker=row['stratum'])
        ready.append((b,entry,row,j,rank,key,arms))
    stream=io.BytesIO()
    with gzip.GzipFile(filename='',fileobj=stream,mode='wb',compresslevel=1,mtime=0)as f:
        f.write(b'{"inputs":'+raw(originals)+b',"items":[')
        count=0
        for b,entry,row,j,rank,key,arms in ready:
            for idx,name in enumerate(branch_order(row,arms)):
                guard()
                c=config['arms'][name]
                w=battle(b,c)
                z=summary(w,b)
                if z['full']:
                    assert z['restore'][0]==(seen or 0),(rank,seen,z['restore'])
                    seen=z['source_steps'];executed+=1
                else:seen=len(b['prefix'])
                info=dict(key=cacheid(row,key[name]),contract=key[name],rank=rank,entry=entry,master=m,arm=name,origin=row['origin'],
                          cell=f"{row['act']}.{row['room']}",j=j,seed=b['seed'],order=idx,donor_win=b['expected']['win'],stratum=row['stratum'],entry_hp=b['entry'],**z)
                if count:f.write(b',')
                f.write(raw(dict(info=info,ticket=w)));count+=1
                del w
        f.write(tail(m,clock()-start,lab.slot,x))
    checksum=publish(group_path(folder,m),stream.getvalue())
    return m,checksum,count,executed,clock()-start
def run(*args):
    import diag,compactread
    fix.read=compactread.lazy
    fix.generate=generate
    if len(args)>8 and args[8]=='1':fix.init=diag.restart
    return fix.run(*args)
def test(tag):
    d=BP/tag
    counts=0
    for path in sorted((d/'receipts').glob('*/*.gz'),key=lambda f:f.stat().st_size)[:5]:
        q=read(path)
        z=b'{"inputs":'+raw(q['inputs'])+b',"items":['+b','.join(raw(a)for a in q['items'])+tail(q['master'],q['service'],q['slot'],q['source'])
        assert z==gzip.decompress(path.read_bytes())
        counts+=len(q['items'])
    print('equal bytes',tag,counts)
if __name__=='__main__':test(*sys.argv[1:])
