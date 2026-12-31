from transfer import *
modes='F21@12,U21@12,F00@12,F20@12,F21@7,plan0@7'
def compare(i,a):
    d=40 if i==4 else 26
    path=namepath('marginal','gap',i,a)
    raw=execute('bridge','bridge',i,a,d,12,0,modes,path)
    rec=read(path.with_suffix('.run'))
    print(i,a,round(rec['elapsed'],1),round(rec['peak']/1e6),flush=True)
    data=list(csv.reader(raw.splitlines()))
    assert len([r for r in data if r[0]=='CHANGE'])==5*len(roots(i,a))
    return data
heads=dict(CHANGE='Jold Jnew delta turns visits tail_old tail_new',PART='cat seg count mass improve worsen pos neg tail_left tail_right',
           SWAP='cat good weighted rank enemy hp phase force weak shield vuln special hand bag energy block t reach x xextra xout xpaid xquote xprice xfuture y yextra yout ypaid yquote yprice yfuture gap gain xres yres')
def aggregate(n):
    with ThreadPoolExecutor(n)as pool:res=list(pool.map(lambda x:compare(*x),grid))
    out=collections.defaultdict(list)
    for (i,a),rs in zip(grid,res):
        for kind,*vals in rs:
            h=('src h dst d start '+heads[kind]).split()
            out[kind].append(dict(i=i,a=a,**dict(zip(h,vals,strict=True))))
    for k,v in out.items():save(W/('bridge-'+k+'.csv'),v)
if __name__=='__main__':aggregate(int(sys.argv[1]))
