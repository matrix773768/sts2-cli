"""Only diagnostic donors. Commit a fragment, then reprice on fresh conditions."""
from trees import *
def eval_root(h,u,r,a,label='probe',tickets=64,flags=0):
    shift=number('independent-tree',r['key'],label)
    t=stamp()
    v=root(h,r,a,tickets,flags,shift=shift)
    wall=duration(t,stamp())
    row=dict(zip(FIELDS,v['D'][0],strict=True))
    assert row['failed']==0 and v['F'][row['j']][2]==row['word']
    if a in ['G1','E2']:
        old=send(u,'menu',r,*r['state'],oldarm(a),12,24)
        assert v['D'][0][:8]==old['D'][0][:8]
        if row['auto']:assert all(abs(f[-1]/(24 if a=='E2' else 1)-j[-1]/1e6)<.00001 for f,j in zip(old['A'],v['F']))
    if tickets:
        check=send(u2(h),'value',r,*r['state'],'price',1,tickets,shift,1<<row['j'])
        assert check['Q'][0][5:]==[q[1] for q in v['Y']]
    save(f"{label}/{r['rank']}-{a}.gz",dict(v,wall=wall,shift=shift))
    return row
def u2(h):return h
def probes():
    def run(k):
        with service(BUILD) as h,service(OLD) as u:
            for i,r in list(enumerate(pilot()))[k::6]:
                for a in ['G1','A1','A2','X1','X2','C55','C110','R110','E2']+(['A3'] if i in [1,2,4] else []):
                    row=eval_root(h,u,r,a)
                print('checked root',i,r['rank'],flush=True)
    with ThreadPoolExecutor(6) as pool:list(pool.map(run,range(6)))
def tune():
    out=[]
    with service(BUILD) as h,service(OLD) as u:
        for r in pilot():
            if r['room']!='Normal':continue
            for a in ['A2','C110','R110']:
                b=policy(h,u,r,a,number('scout-tree',r['key']))
                save('tune/'+r['rank']+'-'+a+'.gz',b)
                out.append(dict(rank=r['rank'],a=a,**info(b,a)))
    table('TUNE.csv',out)
    for a in ['A2','C110','R110']:
        print(a,*[mean(v[k] for v in out if v['a']==a) for k in ('ms','cpu','d2','d3','failed')])
def details():
    with service(BUILD) as h,service(OLD) as u:
        for r in pilot():
            rank=r['rank']
            if rank not in ['21585','22250','25569','27905','28865'] and get('probe/'+rank+'-G1.gz')['D'][0][2]==get('probe/'+rank+'-A2.gz')['D'][0][2]:continue
            for a in ['A2','C110','F100','V2']:
                eval_root(h,u,r,a,'detail',0,13+(2 if a=='V2' else 0))
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
