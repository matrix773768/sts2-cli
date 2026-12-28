"""Post-decision diagnostic. No selection or model has access to these outputs."""
from matron_eval import *
from make2 import b,code,patch,local
from matron_report import fields,path
def build(tag='ml7'):
    d=OUT/tag;d.mkdir(parents=True)
    lib=OUT/'v55c/libcombat_math_engine.rlib'
    x=OUT/'ml5/proof.rs'
    assert pin(x)==get('ml5/proof.json')['code'] and pin(lib)==get('ml5/proof.json')['lib']
    s=code(x)
    s=patch(s,'if v2.w==0{censor+=1}', '''if v2.w==0{censor+=1}
                if v.w>v2.w{
                    println!("LOSS {} {} {w} {} {} {} {word}",i+1,active-1,v.w,v2.w,best.path);
                }''')
    s=patch(s,'if mode=="ask"{stream(b,&mut p)}','''if mode=="ask"||mode=="walk"{price_menu(b,&mut p)}''')
    s+='\n'+local('matron_menu')
    save(d/'proof.rs',s.encode())
    b.compile_one(d,'proof',['--extern','combat_math_engine='+str(lib.resolve()),'proof.rs','-o','proof.exe'])
    save(d/'proof.json',dict(code=pin(d/'proof.rs'),exe=pin(d/'proof.exe'),lib=pin(lib),start=sha(root())))
def proof(arm,tag='ml7',dst='mat-audit',workers='2',limit='500'):
    prefix=f'mat-pass/{arm}'
    lines=get(f'{prefix}/receipt.json')
    cfg,v=expand(arm)
    init=v['initial']
    exe=OUT/tag/'proof.exe'
    assert pin(exe)==get(tag+'/proof.json')['exe']
    keep(f'{dst}/{arm}/plan.json',dict(host=pin(executable('v50')),info=pin(HOME/'matron_menu.py'),
        cfg=asdict(cfg),oracle=pin(exe),root=sha(root()),arm=arm,limit=int(limit),
        purpose='Explain win probability losses for turns 1..4 + highest weighted losses per later turn only. No reselection.'))
    def send(p,buf):
        p.stdin.write(buf);p.stdin.flush()
    workers=int(workers);limit=int(limit);new=[]
    with ExitStack()as stack:
        pool=[stack.enter_context(service('v50'))for _ in range(workers)]
        tp=stack.enter_context(ThreadPoolExecutor(workers))
        p=stack.enter_context(subprocess.Popen([exe,'22','walk'],cwd=exe.parent,stdin=-1,stdout=-1))
        def distribute(j):
            data=[]
            for a in requests[j::workers]:
                s=list(map(int,a['s'].split()))
                y=quote2(pool[j],init,cfg,0,s)
                d=decode(y)
                assert [encoded(pick(dict(d=d))),d['quote'],d['fee'],d['m']]==a['original']
                assert d['j']<len(y['F'])==d['m']
                ids=[encoded(row[2].to_bytes(row[3],'little'))for row in y['F']]
                assert ids[d['j']]==a['move']
                data.append(dict(f=y['F'],ids=ids,idx=d['j']))
            return data
        try:
            send(p,root())
            turn=0;ids=[];requests=[]
            for rawline in p.stdout:
                if rawline.startswith(b'Q '):
                    ids.append(rawline[2:].rstrip());continue
                line=rawline.decode().strip()
                if line=='PRICE':break
                if line.startswith(('F ','G ','FINAL ','A ')):new.append(line)
                if line.startswith('ISSUE '):
                    _,t,n=line.split()
                    turn+=1;assert turn==int(t)and int(n)==len(ids)
                    z=get(f'{prefix}/a{turn}.gz')
                    assert z['id']==sha(b'\n'.join(ids))
                    rows=z['rows']
                    send(p,(' '.join(str(r[0])for r in rows)+'\n').encode())
                    current=ids;ids=[];loss=[]
                if line.startswith('LOSS '):
                    t,k,w,best,actual,route,cmd=map(int,line.split()[1:])
                    assert turn==t and rows[k][0]==cmd
                    loss.append(dict(turn=t,k=k,reach=w,best=best,actual=actual,loss=w*(best-actual),
                            optimal=route,move=cmd,s=current[k].decode(),original=rows[k]))
                if line.startswith('F '):
                    a=line.split()
                    assert sum(t['loss']for t in loss)==int(a[8])-int(a[9])
                    loss.sort(key=lambda r:-r['loss'])
                    keep_here=loss if turn<=4 else loss[:limit]
                    requests.extend(keep_here)
                    print(arm,turn,len(loss),len(keep_here),sum(a['loss']for a in keep_here)/max(sum(a['loss']for a in loss),1),flush=True)
            assert new==lines
            for a,calls in enumerate(tp.map(distribute,range(workers))):
                for k,x in zip(requests[a::workers],calls,strict=True):k.update(x)
            for item in requests:
                send(p,(' '.join(map(str,[item['turn'],item['s'],*item['ids']]))+'\n').encode())
                text=p.stdout.readline()
                while text.startswith(b'ROOT '):text=p.stdout.readline()
                assert text.startswith(b'LABEL ')
                d,x,h,*vals=map(int,text.split()[1:])
                assert x==item['best']and len(vals)==2*len(item['ids']) and vals[2*item['idx']]==item['actual']
                assert item['actual']<=max(vals[::2])<=item['best']<=d
                item.update(den=d,r=h,scores=vals)
            send(p,b'quit\n')
            assert p.stdout.readline().startswith(b'V false ') and not p.wait()
            z=f'{dst}/{arm}/loss.gz'
            if (OUT/z).is_file():assert get(z)==requests
            else:save(z,requests)
            print(arm,'exact labels',len(requests),sum(len(x['ids'])for x in requests))
        finally:
            if p.poll()is None:p.kill()
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
