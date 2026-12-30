"""Same-prefix experiments. The policy sees no experiment id or score."""
from lockactive import *
def lane(op,lane,total):
    cfg=locked()
    rows=group_points('h')
    pn.old.time=pn.Stems()
    with ExitStack()as stack:
        cache={}
        for i,r in enumerate(rows):
            if i%int(total)!=int(lane):continue
            key=r['key'];dest=f'{op}/{key}.gz'
            if (OUT/dest).exists():continue
            guard()
            q=message(r)
            methods=cfg['modes']+['ref']
            random.Random(6539531+i).shuffle(methods)
            if op=='inverse':methods=[m for m in methods[::-1]if m in cfg['inverse']]
            if op=='shadow':
                if i%8!=0:continue
                methods=['restore','same','joint4','mass4','mask4','shuffle4','open4','rank']
            out={}
            if op!='trial':ref=get(f'trial/{key}.gz')['runs']
            for m in methods:
                if m not in cache:cache[m]=stack.enter_context(closing(Wide('release1'if m=='ref'else cfg['tag'])))
                extra={'audit_salt':8150761}if op=='shadow'else {}
                if m in cfg['fuel']:extra['fuel']=cfg['fuel'][m]
                method='same'if m in ('floor','reduced')else m
                with options(method,m=='restore'or op=='shadow',cfg['cut']):
                    out[m]=runq(cache[m],q,r,**extra)
                if op!='trial':
                    a=out[m]['s'];b=ref[m]['s']
                    assert project(a)==project(b),(key,m,[k for k in project(a)if a[k]!=b[k]])
                    assert [o['order']for o in orders(a)]==[o['order']for o in orders(b)]
            compare(out)
            save(dest,orjson.dumps(dict(r=r,order=methods,runs=out,freeze=digest(OUT/'freeze.json'))))
            info(op,i,key)
if __name__=='__main__':
    if sys.argv[1]=='lane':lane(*sys.argv[2:])
    else:lanes(3,'lane',sys.argv[1])
