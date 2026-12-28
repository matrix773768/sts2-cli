"""Additional conditional computation after short-graph pilot, no changes to the comparison."""
from policy6 import *
def extended():
    lock();rows=get('pool.gz')
    todo=tab('POLICY.csv')
    def base(line):return '{}-{}-{}.gz'.format(line['pos'],line['arm'],line['step'])
    (OUT/'tails').mkdir(exist_ok=True)
    def local(worker):
        with serve(TAG)as p,ref()as alt:
            for line in todo[worker::5]:
                n=base(line)
                if line['saved']or (OUT/'tails'/n).is_file():continue
                pos=int(line['pos']);name=line['arm'];at=int(line['step'])
                r=rows[pos//4];u=get('price/'+n);q=get(f'math/{pos}.gz');small=get('policy/'+n)
                v=q['games'][name];j=next(z for z in v['J']if z[0]==at)
                vals=small['v']
                for i in (0,1):
                    if vals[i]['stop']:
                        vals[i]=priceonline(p,alt,r,name,at,u['x'],not i,j,u['z'][i]['route'],6400 if j[4]==1 else 3200)
                    if vals[i]['value']:assert F(vals[i]['value'])>=F(u['z'][i]['l'])
                a,b=[t['value']for t in vals]
                gain=str(F(a)-F(b))if a and b else ''
                if j[4]==1:
                    assert F(b)<=F(j[8],Q)and (not a or F(a)>=F(j[5],Q))
                z=dict(small['summary'],base=a,controller=b,saved=gain,n0=len(vals[0]['memo']),n1=len(vals[1]['memo']))
                print(pos,name,a,b,gain,z['n0'],z['n1']);save('tails/'+n,dict(summary=z,v=vals))
    with ThreadPoolExecutor(5)as pool:list(pool.map(local,range(5)))
    out=[]
    for z in todo:
        folder='policy'if z['saved']else 'tails'
        out.append(dict(folder=folder,**get(folder+'/'+base(z))['summary']))
    table('COMPLETE.csv',out)
if __name__=='__main__':extended()
