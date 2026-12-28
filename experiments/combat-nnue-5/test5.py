"""Frozen evaluation. Panels and roles are determined before accessing outcomes."""
from calibrate5 import *
import native5,lessons5,realfight5 as real
from samples5 import readbin
import numpy as np
LOCK='bdf28a0bbdb7aa7a13caa708d45cf9021a87440df3234067255e0a029c404711'
def locked():
    assert digest(OUT/'lock.json')==LOCK
    v=get('lock.json')
    for f,h in v['integrity'].items():assert digest(OUT/f)==h
    for f,h in v['code'].items():
        if f!='job.py':assert digest(HOME/f)==h,f
    for k,h in v['trained'].items():assert digest(OUT/'weights'/k/'model.bin')==h
    return v
def select(name):
    v=locked();plan=v['fresh'][name];start,end=plan['lo'],plan['hi']
    reg=lessons5.registry()
    assert all(reg[i]['role']==name for i in range(start,end))
    p=get(f'admission/{name}.gz')
    assert p['start']==start and p['end']==end
    normal=choose(p['rows'],'Normal',plan['normal'])
    weak=choose(p['rows'],'Weak',plan['weak'])
    all0,c=real.offers(start,end)
    extra=sum([real.pick(all0,j,plan['native_price'])for j in [1,2,3]],[])
    live=sum([real.pick(all0,j,plan['natural'])for j in [1,2,3]],[])
    rates={}
    for r in extra:
        i=r['i'];j=r['j']
        a=get(f'arrival/arrive/{i}.gz')
        offsets=[r['off']]+[o for k,o,n in a['turns']if k==j and n==2 and o>r['off']][:1]
        for off in offsets:
            rates.setdefault(str(i),[]).append(lessons5.point(i,j,a['fights'][j],off,'ref-N5',12,24,name,True))
    assert set(map(str,[r['index']for r in normal+weak])).issubset(set(map(str,range(start,end))))
    roles=dict(name=name,normal=normal,weak=weak,all=c,entries=extra,real=live,
        ref={i:sorted(g,key=lambda r:r['off'])for i,g in rates.items()},control=plan)
    print(name,len(normal),len(weak),len(live),len(extra),c)
    save(f'{name}/selection.gz',roles)
def freeze(name):
    v=locked()
    z=get(f'{name}/selection.gz')
    assert z['control']==v['fresh'][name]
    return v,z
def store(name,ident,mat,meta,c):
    assert mat.is_file()
    t=OUT/'data'/name
    sizes,x,y,f=readbin(mat,meta)
    c.update(labels=len(x)and len(sizes),quoted=int((sizes>0).sum()),terms=len(x),roots=len(meta))
    save(t/'x.gz',dict(meta=meta,binary=digest(mat),stat=c,ids=ident))
    save(t/'parts.json',dict(parts=[name+'/x'],total=c))
    print(name,c)
def menu_math(name):
    v,z=freeze(name);meta=[];keys=[];requests=[];c=Counter();ident=[]
    rows=z['normal']+z['weak']
    for r in rows:
        requests.append(request(r,'new-M5',32,24,4))
    rawproc=subprocess.run([executable('m1'),G1],input=b''.join(requests),stdout=-1,stderr=-1)
    save(f'{name}/menu-m.gz',rawproc.stdout);assert rawproc.returncode==0,rawproc.stderr[-450:]
    packs=rawproc.stdout.split(b'\nZ ')
    assert len(packs)==len(rows)+1
    for k,(r,body,trail)in enumerate(zip(rows,packs,packs[1:])):
        a=decode5((body if not k else body.split(b'\n',1)[1])+b'\nZ '+trail.split(b'\n',1)[0])
        for root in a['roots']:
            if not root['acts']:c['single']+=1;continue
            j,m,*_=root['h'];b=root['acts']
            if any(-1 in x[12:] for x in b):c['incomplete']+=1;continue
            data=[[y[0],y[3],y[4]*.001,y[5],0,y[12:],[],1 if y[0]==0 or len(b)==m else (len(b)-1)/(m-1)] for y in b]
            assert all(len(y[5])==32 for y in data)
            meta.append([0,r['seed'],k,j,r['room'],m,data])
            ident.append([r['entry'],root['h']])
            keys.append(line(['encode5',*r['code'],*r['state'],*root['s'],len(b),*(a for y in b for a in (y[1],y[2],y[3],y[11]))]))
    dest=OUT/'data'/('math-'+name)/'x.bin';dest.parent.mkdir(exist_ok=True,parents=True)
    p=subprocess.run([executable('net3'),G1,dest],input=b''.join(keys),stdout=-1,stderr=-1)
    assert p.returncode==0 and len(keys)==p.stdout.count(b'Z '),p.stderr[-426:]
    store('math-'+name,ident,dest,meta,c)
def menu_native(name):
    v,z=freeze(name);p=native5.start('live1')
    folder=f'{name}/reveal';shots=0
    for i,b in z['ref'].items():
        guard();target=f'{folder}/{i}.gz'
        if (OUT/target).exists():continue
        q=lessons5.question(int(i),'arrive',b)
        try:w=native5.ask(p,q)
        except ValueError as err:
            w=dict(error='panic',why=str(err),rows=[])
            native5.close(p);p=native5.start('live1')
        save(target,dict(request=q,response=w,tag='live1'))
        shots+=sum(len(r.get('rows',[]))*24 for r in w['rows'])
    assert native5.close(p)==0
    print(name,shots)
    from samples5 import nativebatch
    dest=OUT/'data'/('native-'+name)/'x.bin';dest.parent.mkdir(exist_ok=True,parents=True)
    meta,d=nativebatch('live1',folder,list(map(int,z['ref'])),dest,{})
    store('native-'+name,list(z['ref']),dest,meta,d)
def static(name):
    v,z=freeze(name)
    with tree('net3',v['order'][:4])as p:
        for i,r in enumerate(z['normal'][:z['control']['static']]):
            guard()
            f=f'{name}/static/{i}.gz'
            if (OUT/f).exists():continue
            salt=number('audit-M5',r['entry'])
            runs={}
            for k in 'EMBL':
                mode,fuel=v['arms'][k]
                runs[k]=compare(p,r,mode,fuel,salt,32,5 if k=='E'else 0)
            for k in 'MBL':
                for a,b in zip(runs['E']['Q'],runs[k]['Q']):
                    assert a[1:4]==b[1:4] and a[18:]==b[18:]
                    if k!='B':assert a[6]==b[4]
            save(f,dict(entry=r['entry'],ref=salt,runs=runs))
            if i%10==0:print(name,i)
def games(name):
    v,z=freeze(name);a=z['control']
    assert (OUT/name/'static'/f'{a["static"]-1}.gz').exists()
    with tree('net3',v['order'][:4])as p:
        for k in 'EMBmb':play(p,z['normal'][0],*v['arms'][k],1)
        for i,r in enumerate(z['normal']+z['weak']):
            arms='EMBmbG'+('Ll'if i<a['same']else'')
            for j in range(a['tickets']):
                guard();f=f'{name}/plays/{i}-{j}.gz'
                if (OUT/f).exists():continue
                ticket=number('external-math5',r['entry'],j)
                at=(i+j*3)%len(arms);order=arms[at:]+arms[:at]
                runs={}
                for k in order:
                    if k=='G':
                        runs[k]=request5(p,r,'fight5',[0,0,0,0,0,0,60000,0,ticket,0,0])
                    else:runs[k]=play(p,r,*v['arms'][k],ticket)
                save(f,dict(key=r['entry'],runs=runs,ticket=ticket,order=order))
            if i%5==0:print(name,i,now())
def live(name):
    v,z=freeze(name)
    real.lives('live1',name+'/real',z['real'])
def go(channel,split):
    for a in channel.split(','):dict(select=select,math=menu_math,native=menu_native,static=static,games=games,live=live)[a](split)
if __name__=='__main__':go(*sys.argv[1:])
