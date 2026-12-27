"""Public result reader. Exact costs and regret accounting before any aggregation."""
from fractions import Fraction as F
from collections import defaultdict,Counter
import json,gzip,csv,sys,io
from study import OUT,ROOT,cases,sha
from ledger import UNIT,verify

DEST=ROOT/'docs/combat-tail-lab'

def item(v,folder,level):
    path=OUT/folder/f"{v['j']}-{level}.gz"
    data=path.read_bytes()
    x=json.loads(gzip.decompress(data))
    assert x['cfg'][3]==level and all(v[k]==x[k] for k in ['j','rank','enemy','group'])
    result=dict(folder=folder,j=v['j'],rank=v['rank'],group=v['group'],room=v['room'],enemy=v['enemy'],
                level=level,cap=x['cfg'][0],lower_cap=x['cfg'][1],edits=x['cfg'][2],style=x['cfg'][4],sha256=sha(data))
    if 'error'in x:
        return dict(result,status='error')
    work,rows,rules,cycles,cut,ns,raw,price=x['plan']
    result.update(nodes0=work,fan0=rows,rules0=rules,cycles=cycles,cuts=cut,plan_ns=ns)
    if 'verify' not in x:
        assert raw==price==2**64-1
        return dict(result,status='open')
    rec=verify(x,v['path'])
    low,n,pos,moves,atoms,cuts,calc,review=x['lower']
    op,better,r,replaced,gross,upper,built,expanded,elapsed=x['repair'][:9]
    kept,one,two,exposed,direct,before,after,tickets,many,total,old,final,check,again=x['verify']
    assert built==again and built<=x['cfg'][0]
    if 'symbol' in x:
        compact,checked,symbol_ns,physical_ns=x['symbol']
        result.update(compact=compact,symbol_nodes=checked,symbol_ns=symbol_ns,physical_ns=physical_ns)
    result.update(status='pass' if upper-low<=2*UNIT else 'wide',initial_pass=int(price-low<=2*UNIT),
                  coarse_pass=int(raw-low<=2*UNIT),low=low,coarse0=raw,u0=price,u1=upper,coarse1=gross,
                  bound_nodes=n,positive=pos,bound_edges=moves,bound_support=atoms,bound_cuts=cuts,lower_ns=calc,
                  check_lower_ns=review,reopen=op,accepted=better,quote=r,replaced=replaced,built=built,expanded=expanded,
                  repair_ns=elapsed,kept=kept,direct=one,bridge=two,actual_first=exposed,free_first=direct,
                  paid_first=before,second=after,tickets=tickets,multi=many,check_both_ns=check,**rec)
    return result

def cases_in(folder,levels,access):
    pin=json.loads((OUT/folder/'lock.json').read_bytes())
    assert pin['argv'][2]==','.join(map(str,levels))
    assert len(set(pin['entries']))==len(pin['entries'])
    assert len(list((OUT/folder).glob('*.gz')))==len(levels)*len(pin['entries'])
    for j in pin['entries']:
        for level in levels:
            yield item(access[j],folder,level)

def write_table(p,rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    write(p,buf.getvalue().encode())

def write(p,data):
    if p.exists():assert p.read_bytes()==data,p
    else:
        with p.open('xb')as f:f.write(data)

def describe(rows):
    for group in ['known','hard','extra']:
        for level in range(4):
            sample=[y for y in rows if y['group']==group and y['level']==level]
            if not sample: continue
            status=Counter(y['status']for y in sample)
            ok=[y for y in sample if y['status']=='pass']
            finite=[y for y in sample if 'ev'in y]
            print(group,level,len(sample),dict(status),'raw/first/repair',
                sum(y['coarse_pass']for y in finite),sum(y['initial_pass']for y in finite),len(ok),
                'over2',sum(F(y['max_local'])>2 for y in ok),'cover',sum(F(y['macro_mass'])>0 for y in ok))
            if group=='hard':print('passes',[y['j']for y in ok])

def retry(name,access,folders):
    """Separate, larger lower-bound diagnostic only. Never change an upper policy."""
    from floor8 import worker8,subject,below
    roots=defaultdict(list)
    for part in folders:
        for path in (OUT/part).glob('*-3.gz'):
            x=json.loads(gzip.decompress(path.read_bytes()))
            assert x['rank']==access[x['j']]['rank']
            if 'repair' in x:
                roots[x['j']].append((x['repair'][5],x['lower'][0],part))
    results=[]
    with worker8('end8')as u:
        for j in sorted(roots):
            a=roots[j]
            price,_,origin=min(a)
            low=max(n for _,n,_ in a)
            if price<=low+2*UNIT:continue
            v=access[j]
            g,s=subject(v)
            steps=[]
            for cfg in [(1,32000,1200),(2,92000,1600),(3,156000,1600)]:
                y=below(u,g,s,cfg)
                assert y['unit']==UNIT and y['low']<=price
                steps.append(y)
                low=max(low,y['low'])
                if price<=low+2*UNIT:break
            r=dict(j=j,rank=v['rank'],group=v['group'],policy=origin,price=price,
                lower_initial=max(n for _,n,_ in a),lower=low,result='pass' if price<=low+2*UNIT else 'wide',
                log=json.dumps(steps,separators=(',',':')))
            results.append(r)
            print(j,price,low,r['result'])
    write_table(OUT/(name+'.csv'),results)

def compact_check(name,access,folders):
    """Run with no physical re-expansion of certified endings, compare the whole program."""
    from study import BIN,collect
    allrows=[]
    for folder in folders:
        pin=json.loads((OUT/folder/'lock.json').read_bytes())
        for j in pin['entries']:
            path=OUT/folder/f'{j}-3.gz'
            full=json.loads(gzip.decompress(path.read_bytes()))
            if 'verify' not in full:continue
            assert full['rank']==access[j]['rank']
            y=collect(access[j],full['cfg'],True)
            assert 'error' not in y and y['symbol'][0]==1 and y['symbol'][3]==0
            assert full['witness']==y['witness']
            for key,skip in [('plan',{5}),('lower',{6,7}),('repair',{8}),
                             ('verify',{3,4,5,6,8,12})]:
                assert all(a==b for i,(a,b)in enumerate(zip(full[key],y[key],strict=True)) if i not in skip)
            allrows.append(dict(folder=folder,j=j,rank=full['rank'],group=full['group'],
                 binary=sha(BIN.read_bytes()),source=sha(path.read_bytes()),
                 graph=sha(('\n'.join(y['witness'])+'\n').encode()),nodes=y['verify'][0],
                 compressed=y['symbol'][1],symbol_ns=y['symbol'][2],full_check_ns=full['verify'][12],
                 compact_check_ns=y['verify'][12],compact_plan_ns=y['plan'][5]+y['repair'][8]))
            if len(allrows)%16==0:print('identical',len(allrows))
    write_table(OUT/(name+'.csv'),allrows)
    print('identical total',len(allrows))

def replay_floors(name,access):
    """Refresh only the historical tiers that can decide a previously open verdict."""
    from strictopen8 import packet,TIERS,worker8,read
    from floor8 import subject
    out=[]
    with worker8('end8')as u:
        for j in (90,92,97,117,168,199,245):
            v=access[j]
            g,s=subject(v)
            source='bankD' if v['group']!='extra' else 'extraD'
            strategy=OUT/source/f'{j}-3.gz'
            target=json.loads(gzip.decompress(strategy.read_bytes()))['repair'][5]-2*UNIT
            for tier,settings in enumerate(TIERS):
                doc=read(packet(j,tier))
                if doc['lo']<target:continue
                cfg=settings[:4]
                values=list(map(int,u.call(g,'tight',s,*cfg)))
                assert values[0]==UNIT and values[1]==doc['lo']>=target
                out.append(dict(j=j,rank=v['rank'],tier=tier,target=target,lower=values[1],
                     cfg=json.dumps(cfg),raw=json.dumps(values),prior_sha=sha(packet(j,tier).read_bytes())))
                print(j,tier,target,values[1])
                break
            else:raise AssertionError(j)
    write_table(OUT/(name+'.csv'),out)

def main(mode,filename,*config):
    access={v['j']:v for v in cases()}
    if mode=='compact':
        return compact_check(filename,access,config)
    if mode=='replay':
        return replay_floors(filename,access)
    if mode=='lower':
        return retry(filename,access,config)
    results=[]
    for s in config:
        folder,levels=s.split('=')
        part=list(cases_in(folder,list(map(int,levels)),access))
        print(folder,len(part))
        results+=part
    describe(results)
    assert not any(x['status']=='error' for x in results)
    if mode=='draft':
        write_table(OUT/(filename+'.csv'),results)
    elif mode=='table':
        write_table(DEST/(filename+'.csv'),results)
    else:assert mode=='check'
if __name__=='__main__':main(*sys.argv[1:])
