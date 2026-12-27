"""DEV-only low-cost exercise of whole battles. Not a frozen validation set."""
from roll8 import *
from walk8 import panel
def run(tag,scan,label,arm='X',first='0',end='9999'):
    bind8()
    pool=list(panel(scan));res=set(read(Z/'donors.gz')['reserved'])
    assert all(r['donor']not in res for r,*_ in pool)
    pool.sort(key=lambda t:(t[2]['previous'],t[1]['room']!='Normal',t[2]['key']))
    if label.startswith('new'):
        earlier={t[1] for t in read(Z/'scout/x39/list.gz')['rows']}
        used={t[1]for t in read(Z/'scout/t46/list.gz')['rows'][:1024]}
        pool=[t for t in pool if t[0]['rank']not in used or t[0]['rank']not in earlier]
        pool.sort(key=lambda t:(t[0]['rank']in earlier,t[2]['previous'],-len(t[1]['bars']),t[1]['room']!='Normal',t[2]['key']))
    out=Path('scout')/label
    save(out/'list.gz',dict(tag=tag,scan=scan,arm=arm,rows=[[a['key'],r['rank'],a['previous']]for r,v,a,_ in pool]))
    print(len(pool),timestamp())
    lab=Life();g3=Probe('g3');fails=0
    try:
        with worker8(tag)as u:
            for j in range(int(first),min(int(end),len(pool)),128):
                group=[t[0]for t in pool[j:j+128]]
                outdata=actual(group);batch=[]
                for r in group:
                    x=outdata[r['entry']]
                    z=drive(lab,x['request'],u,arm,quote)
                    try:
                        receipt(g3,x,z)
                        if not z.get('error'):assert z['bills']==z['paid']and z['hashes'][0]==r['public']
                    except Exception:z['error']=traceback.format_exc()[-1200:]
                    if z.get('error'):
                        fails+=1
                        if u.p.poll()is not None:u.__init__(tag)
                        print('reject',r['rank'],len(z['tape']),z['error'].strip().splitlines()[-1][:95])
                    else:
                        z={k:z[k]for k in ('clock','codes','tape','bills','loss','drink','death','settled','off','profile')}
                    batch.append(dict(key=key(r),rank=r['rank'],record=z))
                save(out/f'part-{j}.gz',batch)
                print(j,len(batch),fails,timestamp(),flush=True)
    finally:lab.close();g3.close()
if __name__=='__main__':run(*sys.argv[1:])
