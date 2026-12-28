"""Execute one post-hoc swap on actual subsequent Press policies. No retraining or root selection."""
from matron_swap import *
def run(workers='5',dst='mat-cash',base='Press',check='0',eps='400',cap8='16000',cap9='48000'):
    other=ARMS[base];cfg,v=expand(base)
    assert v['initial']==expand(other)[1]['initial']
    d,opt,_,law,_=roots();best=opt['win'][0]
    exe=OUT/'ml6/proof.exe';assert pin(exe)==get('ml6/proof.json')['exe']
    keep(dst+'/plan.json',dict(cfg=asdict(cfg),swap=asdict(expand(other)[0]),only=7,exe=pin(exe),base=base,
      host=pin(executable('v50')),eps=int(eps),cap8=int(cap8),cap9=int(cap9),info=pin(HOME/'matron_cash.py')))
    count=int(workers)
    with ExitStack()as stack:
        pool=[stack.enter_context(service('v50'))for _ in range(count)]
        tp=stack.enter_context(ThreadPoolExecutor(count))
        p=stack.enter_context(subprocess.Popen([exe,'22','walk'],cwd=exe.parent,stdin=-1,stdout=-1))
        p.stdin.write(root());p.stdin.flush()
        ids=[];weight=[];chance=[];lines=[];j=0;upper=unk=0;data=[]
        def consult(i):
            return [(k,one(pool[i],setting,v['initial'],{},ids[k]))for k in todo[i::count]]
        try:
            for binary in p.stdout:
                if binary.startswith(b'Q '):
                    _,u,c,s=binary.rstrip().split(b' ',3)
                    weight.append(int(u));chance.append(int(c));ids.append(s);continue
                line=binary.decode().strip()
                if line.startswith('ISSUE'):
                    j+=1;n=len(ids)
                    assert list(map(int,line.split()[1:]))==[j,n]
                    guard();field=sha(b'\n'.join(ids));out=f'{dst}/a{j}.gz'
                    setting=expand(other)[0] if j==7 else cfg
                    if j<=6:
                        z=get(f'mat-pass/{base}/a{j}.gz')
                        assert z['id']==field
                        ys=z['rows']
                    else:
                        ys=[None]*n
                        if j<=8:
                            source=input_data(base,j)
                            if j==7:
                                for k,a in get(f'mat-swap/{base}/7.gz'):
                                    assert source[k][4]in (None,a)
                                    source[k][4]=a
                            cache={r[0].encode():r[4 if j==7 else 3] for r in source}
                            ys=[cache.get(x)for x in ids]
                            if j==7:assert all(ys)
                            del cache,source
                    missing=sorted((k for k,y in enumerate(ys)if y is None),key=lambda k:-weight[k])
                    rest=sum(weight[k]for k in missing);use=0
                    while use<min(len(missing),int(cap8 if j==8 else cap9))and rest>best*int(eps)//1000000:
                        rest-=weight[missing[use]];use+=1
                    todo=missing[:use]
                    print(j,n,len(missing),use,rest/best,flush=True)
                    if (OUT/out).exists():
                        z=get(out)
                        assert z['id']==field and len(z['rows'])==n
                        for i,y in enumerate(ys):
                            if y:assert z['rows'][i]==y
                        ys=z['rows']
                    else:
                        assert not int(check)
                        for commands in tp.map(consult,range(count)):
                            for k,y in commands:ys[k]=y
                        save(out,dict(id=field,rows=ys))
                    assert sorted(missing[use:])==[i for i,y in enumerate(ys)if not y]
                    for idx in [i for i,y in enumerate(ys)if y][::673]:
                        assert one(pool[0],setting,v['initial'],{},ids[idx])==ys[idx]
                    upper+=rest;unk+=sum(chance[k]for k in missing[use:])
                    data.append(dict(prefix=base,t=j,actor=other if j==7 else base,states=n,cached=n-len(missing),
                        new=use,skip=len(missing)-use,suspended=unk,open_w=upper))
                    p.stdin.write((' '.join(str(y[0])if y else '0'for y in ys)+'\n').encode());p.stdin.flush()
                    ids=[];chance=[];weight=[]
                if line.startswith(('F ','A ','G ','CLIP ','FINAL')):
                    lines.append(line)
                    if line.startswith('F '):
                        if j<=6:assert line==get(f'mat-pass/{base}/f{j}.json')
                        y=fields([line],'F')[0]
                        assert (best if j==1 else data[-2]['possible'])==y[7]>=y[8]>=y[10]+upper
                        data[-1].update(possible=y[8],done=y[10],den=d,ceiling=y[8]/d,secured=y[10]/d)
                    if line.startswith('CLIP '):
                        assert list(map(int,line.split()[1:5]))==[j,data[-1]['skip'],unk,upper]
            assert not p.wait()
            den,w,h=fields(lines,'FINAL')[0]
            assert den==d and data[-1]['done']==w and data[-1]['possible']==w+upper
            keep(dst+'/receipt.json',dict(lines=lines,table=data))
            print(base,j,w/d,(w+upper)/d,w/best,(w+upper)/best)
        finally:
            if p.poll()is None:p.kill()
def validate(mode='peek',dst='mat-cash'):
    z=get(dst+'/receipt.json')
    rows=z['table'];a=rows[0]['prefix']
    sw=list(csv.DictReader((DOC/'MATRON-SWITCH.csv').open(encoding='utf8')))
    row,=[q for q in sw if q['prefix']==a and q['t']=='7']
    assert rows[6]['possible']==int(row['lower'])==int(row['upper'])
    d,w,h=fields(z['lines'],'FINAL')[0]
    assert sum(x[2]for x in fields(z['lines'],'A'))==w
    assert sum(x[2]*x[1]for x in fields(z['lines'],'A'))==h
    for v in rows:
        assert v['new']+v['skip']+v['cached']==v['states']
        assert v['open_w']<=v['suspended']<=d-v['done']
    if mode=='table':table('MATRON-CASH.csv',rows)
    if mode=='verify':
        assert list(csv.DictReader((DOC/'MATRON-CASH.csv').open(encoding='utf8')))==[{k:str(y)for k,y in x.items()}for x in rows]
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
