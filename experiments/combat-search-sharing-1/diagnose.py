"""Post-registered diagnostics only. Original receipts are strictly read-only."""
from lockss import *
from battlesss import run
from meterss import native,combat_tables
def fresh():
    return {'solo':arm(mode=0,budget=125)}
def supplemental(lane,total):
    v=locked()
    spec=fresh()
    held=[r for r in panel('held')if get('base/'+r['id']+'.gz')['result']['arm']=='H']
    run('held','solo',v['tag'],spec,held,sha(raw(spec)),int(lane),int(total),False)
def serial():
    v=locked();cfg=dict(registry(),**fresh())
    timer(v['tag'],'held','rank0,solo,rank1',72,2,'extra',cfg)
def tails():
    v=locked()
    methods=['b7','same','sibling','rank0']
    d=native('held');seq=[]
    for code in ['M','H']:
        for method in methods:
            a=sorted([x for x in d if x['code']==code and x['method']==method],key=lambda z:-z['rel'])
            seq.append(a[0]['id']);seq.append(a[1]['id'])
    seq=list(dict.fromkeys(seq))
    entries=get('sample.json')['keys']
    with ExitStack()as ctx:
        g=ctx.enter_context(closing(api.pv.Verify()))
        hosts={name:ctx.enter_context(closing(Client('b7'if name=='b7'else v['tag'])))for name in methods}
        for i,key in enumerate(seq):
            guard()
            filename='tails/'+key+'.gz'
            if (OUT/filename).exists():continue
            src=get('native/held/'+key+'.gz');r=entries[key]
            donor=api.pv.from_p2(g.probe,'dev',(r['i'],r['j']))
            q=req(r)
            assert q==api.hdr(donor['prefix'])
            order=methods+['P']
            random.Random(49008+i).shuffle(order)
            rows={}
            for name in order:
                if name=='P':
                    z=g.original(donor);x=dict(status='complete',ns=z['whole'],result=z)
                else:
                    cfg=v['configs'][name]
                    with apply(cfg):x=hosts[name].fight(q,take=name=='b7',fuel=580*cfg['budget'])
                    x.pop('roots',None)
                    assert x['status']=='complete'
                    g.independent(donor,x['result'])
                validate(x)
                a=x['result'];b=src['runs'][name]['result']
                assert all(a[z]==b[z]for z in ['tape','paid','settled','won','drink'])
                rows[name]=x
            save(filename,orjson.dumps(dict(order=order,r=r,runs=rows,enc=src['enc'],entry=src['entry'])))
            info(key,[round(rows[n]['ns']/1e6,1)for n in order])
def verify_side():
    v=locked();c=Counter();pins={}
    with closing(api.pv.g.Probe('g3'))as probe:
        for r in panel('held'):
            if get('base/'+r['id']+'.gz')['result']['arm']!='H':continue
            name=f"native/solo/{r['id']}.gz"
            pins[name]=digest(OUT/name)
            x=get(name)
            assert x['receipt']==sha(raw(fresh())) and x['tag']==v['tag']
            y=x['runs']['solo']
            if y['status']!='complete':
                c['gap']+=1;continue
            assert y['result']['arm']=='H'
            donor=api.pv.from_p2(probe,'dev',(r['i'],r['j']))
            assert cold.physical_replay(probe,req(r),y['result'])==donor['frame']
            c.update(validate(y));c['verified']+=1
    info(c['verified'],c['gap'],save('verify/solo.json',dict(files=pins,stats=c,spec=fresh())))
def supplement():
    data=[x for x in native('held')if x['code']=='H']
    start=[x for x in data if x['method']=='same']
    for row in start:
        a=get('native/solo/'+row['id']+'.gz')['runs']['solo']
        z=a.get('result',{})
        data.append(dict(row,method='solo',status=a['status'],pos=0,ms=a['ns']/1e6,ns=a['ns'],
            rel=row['rel']*a['ns']/row['ns'],win=int(z.get('won',False)),hp=z.get('settled'),
            paid=z.get('paid'),pots=z.get('drink'),toss=z.get('discard'),acts=len(z.get('tape',[])),tape=sha(raw(z.get('tape',[])))))
    tab=combat_tables(data,[('same','solo'),('solo','rank0'),('solo','rank1')],['H','H-Boss','H-short'])
    return tab

def register_extra():
    from strongss import register_rows
    from contest import gate,first
    from matrixss import confirm
    v=locked()
    rows=[]
    for r in sample('held'):
        src=OUT/'fixed/hf'/(r['key']+'.gz');x=read(src)
        table=OUT/'matrix/hm'/src.name;mat=read(table)['table']
        hh=ledger(x)
        a,b,c=confirm(mat,x)[2]
        items={'base':[b,digest(src)]}
        for label,m in [('rank0',2),('rank1',12)]:
            partner=b
            if c:partner=first(mat['stages'],b,hh[2][3],hh[m][3],4,.15)[0]
            choice=gate(mat['stages'],b,partner,48)[0]
            items[label]=[choice,digest(table)]
        ids=list(dict.fromkeys(v[0]for v in items.values()))
        if len(ids)>1:rows.append(dict(r=r,ids=ids,menu=menu(x),items=items))
    register_rows(rows,'rc',43,'base,rank0,rank1','held')
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(3,'solo')
    elif cmd=='solo':supplemental(*a)
    elif cmd=='verify':verify_side()
    elif cmd=='tails':tails()
    elif cmd=='clock':serial()
    elif cmd=='plan':register_extra()
    else:raise ValueError(cmd)
