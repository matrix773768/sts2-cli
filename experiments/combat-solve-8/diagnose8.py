from walk8 import *
def drill(label,*ranks):
    rows=preflight();bind8();prev=read(Z/'walk'/f'{label}.gz');tag=prev['tag']
    failed=[z for z in prev['results']if z['status']=='fail'and(not ranks or z['rank']in ranks)]
    examples={};[examples.setdefault(z['rank'],z)for z in failed]
    with worker8(tag)as u:
        for r,f in frames():
            k=r['rank']
            if k not in examples:continue
            z=examples[k];s=tuple(map(int,z['s']));a=z['steps'][-1]['id']
            g=Game8(restored(r,f));b=z['nf'].get('board')
            print(k,'action',a,'energies',f['board']['energy'],f['board']['max_energy'])
            if not b:print('terminal',z['nf']['settled'],z['error'].splitlines()[-1][:140]);continue
            cost,draw,turn,d,steps=u.step(g,s,a)
            bad=Counter();near=[]
            for w,y in steps:
                try:project8(g,y,b)
                except Exception as ex:
                    frame=traceback.extract_tb(ex.__traceback__)[-1]
                    bad[frame.line[:100]]+=1
                    near.append((int(y[0]==g.bin(b['hand']))+int(y[1]==sum(g.bit(v)*n for v,n in b['bag'])+g.bin(b['top']))+int(y[2]==g.bin(b['discard'])),y,str(ex)[:140]))
            print('all',len(steps),cost,draw,d,'bad',bad.most_common(4))
            if not near:continue
            hits,y,exc=max(near)
            print('near',hits,exc,[(i,q)for i,q in enumerate(y[3:])if q], 'b',b['hp'],b['block'],b['energy'],b['powers'])
if __name__=='__main__':drill(*sys.argv[1:])
