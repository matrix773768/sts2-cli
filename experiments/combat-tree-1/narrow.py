from full import *
NARROW='narrow'
NF=EXTRA+'aug switches slow'.split()
def partial(h,r,a,salt=0,tickets=0,flags=0,cmd='frozen',current=None):
    return send(h,cmd,r,a[0],LIMIT,0,3,1,int(a[1:]),flags,salt,tickets,*([] if current is None else current))
def thin(h,r,a,salt):
    st=stamp();v=partial(h,r,a,salt,cmd='forest');tm=duration(st,stamp())
    (paid,won,last),=v['B']
    assert paid==sum(d[5] for d in v['D']) and not any(d[22] for d in v['D'])
    return dict(paid=paid,won=won,last=last,steps=v['D'],salt=salt,ns=v['ns'],wall=tm['wall'],cpu=tm['cpu'])
def describe(b,a):
    if a[0] not in 'WB':return account(b,a)
    rows=[dict(zip(NF,d,strict=True)) for d in b['steps']]
    z=account(dict(b,steps=[d[:len(EXTRA)] for d in b['steps']]),a)
    return dict(z,**{k:sum(r[k] for r in rows) for k in ['aug','switches','slow']})
def check():
    def work(k):
        out=[]
        with service(NARROW) as h,service(FULL) as u:
            for r in pilot()[k::6]:
                ref=get(f"survey/{r['rank']}-D1.gz")
                arms=['W0','W15','W100','X1']
                prev=None
                for a in arms:
                    if a=='X1':v=branch(u,r,a)
                    else:v=partial(h,r,a)
                    save('ncheck/'+r['rank']+'-'+a+'.gz',v)
                    x=v['D'][0]
                    assert x[22]==0 and x[28]==0
                    price=[z[-1] for z in v['F']]
                    if a=='W0':orig=v
                    if a in ('W100','X1'):
                        target=ref if a=='W100' else orig
                        assert x[:9]==target['D'][0][:9] and v['F']==target['F'] and v['O']==target['O'],(r['rank'],a)
                    if a!='X1':
                        assert prev is None or all(x<=y for x,y in zip(price,prev))
                        prev=price
                    out.append(dict(rank=r['rank'],a=a,ix=x[2],quote=x[9]/1e9,ms=x[10]/1e6,calls=x[18],work=x[30],
                              augmented=x[35] if len(x)>35 else 0,switches=x[36] if len(x)>35 else 0,slow=x[37] if len(x)>35 else 0))
                print('match',r['rank'],[round(u['ms']) for u in out[-4:]])
        return out
    with ThreadPoolExecutor(6) as ex:out=sum(ex.map(work,range(6)),[])
    table('NARROW_PILOT.csv',out)
if __name__=='__main__':check()
