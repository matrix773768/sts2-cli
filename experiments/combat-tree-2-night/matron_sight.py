"""Recover two public T7 reversals, all prices and feasible win values."""
from matron_swap import *
def main(mode='table'):
    grid,init=define()
    tips=[q for q in csv.DictReader((DOC/'MATRON-TIP.csv').open(encoding='utf8')) if q['prefix']=='Press' and q['t']=='7']
    assert len(tips)==2
    keys={v['state']for v in tips};wanted={}
    for s,*_ in input_data('Press',7):
        k=sha(raw(list(map(int,s.split()))))
        if k in keys:wanted[k]=s
    assert set(wanted)==keys
    exe=OUT/'ml8/proof.exe';assert pin(exe)==get('ml8/proof.json')['exe']
    out=[]
    with service('v50')as h,subprocess.Popen([exe,'22','ask'],cwd=exe.parent,stdin=-1,stdout=-1)as p:
        try:
            p.stdin.write(root());p.stdin.flush()
            for buf in p.stdout:
                if buf.startswith(b'PRICE'):break
            for tip in tips:
                s=wanted[tip['state']]
                for arm,cfg in grid.items():
                    y=quote2(h,init,cfg,0,tuple(map(int,s.split())));idx=decode(y)['j']
                    ids=[encoded(row[2].to_bytes(row[3],'little'))for row in y['F']]
                    p.stdin.write((' '.join(map(str,[7,s,*ids]))+'\n').encode());p.stdin.flush()
                    line=p.stdout.readline().split()
                    assert line[0]==b'LABEL'
                    den,bw,br,*vs=map(int,line[1:])
                    assert bw/den==float(tip['best'])and max(vs[::2])<=bw
                    for i,(f,cmd)in enumerate(zip(y['F'],ids)):
                        d=dist2(y,i)
                        out.append(dict(hp=tip['hero'],foe=tip['foe'],hand=tip['hand'],state=tip['state'],arm=arm,index=i,chosen=int(i==idx),
                            path=path(cmd),shallow=f[8]/1e9,price=f[-1]/1e9,paid=f[4],exact=vs[i*2]/den,max_win=bw/den,
                            d1=d['reach1'],d2=d['reach2'],d3=d['reach3'],
                            **{k:sum(d[k+str(j)]for j in range(9))for k in ('term','pending','group','fixed')}))
                        if i==idx and arm in ARMS:
                            alt=arm=='Rotate'
                            assert path(cmd)==tip['alternative'if alt else'chosen']
                            assert out[-1]['price']==float(tip['alt_quote'if alt else'quote'])
                            assert out[-1]['exact']==float(tip['alt_win'if alt else'win'])
                    z=out[idx-len(ids)]
                    print(tip['hero'],arm,z['path'],z['shallow'],z['price'],z['d2'],z['exact'])
            p.stdin.write(b'quit\n');p.stdin.flush()
            assert p.stdout.readline().startswith(b'V false ')and not p.wait()
        finally:
            if p.poll()is None:p.kill()
    if mode=='table':table('MATRON-SIGHT.csv',out)
    if mode=='verify':
        assert list(csv.DictReader((DOC/'MATRON-SIGHT.csv').open(encoding='utf8')))==[{k:str(y)for k,y in x.items()}for x in out]
if __name__=='__main__':main(*sys.argv[1:])
