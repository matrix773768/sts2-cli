"""Reconcile development panel denominators and cold certificate endpoints.
Keep every scheduled case even when the final search did not finish.
"""
from evidence5 import *
from statistics import median
def panels():
    paths=[J/'grid',*sorted(x.parent for x in (J/'panels').glob('*/plan.json'))]
    return {q.name:read(q/'plan.json')['rows']for q in paths if q.name!='choices'}
def layers5(spec):
    details=defaultdict(list)
    for tag in ['batch1','wide']:
        for p in sorted((J/'cert'/tag).glob('*/checked.json')):
            row=norm(p);details[row['key']].append(row)
    for tag in sorted((set(spec)-{'grid'})|{'trance','duo','sh1','sh2','sh3','sh4'}):
        for p in sorted((J/'reach'/tag).glob('*/*/result.json')):
            row=norm(p);details[row['key']].append(row)
    return details
def rate(value,base):return round(value/base,5)if base and value!=''else ''
def rows5():
    spec=panels();details=layers5(spec)
    assert set(details)<={v['name']for arr in spec.values()for v in arr}
    table=[];pairs=[];long=[]
    for tag,rows in spec.items():
        for c in rows:
            k=c['name'];f=J/f'grid/native/{k}.gz'
            v=dict(test=tag,key=k,group=c['group'],enc=c['control']['enc'],master=c['s'],edit=c['mechanism'],
                hp='',deck='',native_loss='',dead='',actions='',native_source='')
            arr=details[k]
            if f.is_file():
                a=read(f);b=a['actual'];assert a['case']==c
                assert all(w['root']==sha(raw(a['frame']))and w['open']==1 for w in arr),k
                v.update(hp='/'.join(map(str,a['hp'])),deck=len(a['frame']['deck']),native_loss=b['loss'],dead=b['dead'],
                         actions=len(b['tape']),native_source=hashfile(f))
            else:assert not arr,k
            v.update(combine(arr));table.append(v);long+=arr
        group=[r for r in table if r['test']==tag]
        for x in group:
            if not x['native_source']:continue
            baseline=[b for b in group if b['master']==x['master']and b['edit']in ('base','Base','D0')and b['hp']==x['hp']]
            if not baseline:continue
            [b]=baseline
            def history(r):
                return {(w['version'],w['depth']):w for w in details[r['key']]if w['lo']!=''}
            left=history(b);right=history(x)
            match=sorted(left.keys()&right.keys(),key=lambda a:(a[1],a[0]))
            if not match:continue
            ij=match[-1];y=left[ij];z=right[ij]
            l=lambda r:F(r['lower'])if r['lower']else None
            u=lambda r:F(r['upper'])if r['upper']else None
            pairs.append(dict(test=tag,base=b['key'],case=x['key'],version=ij[0],depth=ij[1],base_nodes=y['nodes'],
                case_nodes=z['nodes'],node_x=rate(z['nodes'],y['nodes']),base_ms=y['solve_ms'],case_ms=z['solve_ms'],
                cpu_x=rate(z['solve_ms'],y['solve_ms']),base_wall_ms=y['wall_ms'],case_wall_ms=z['wall_ms'],
                wall_x=rate(z['wall_ms'],y['wall_ms']),save_lo=str(l(b)-u(x))if l(b)!=None and u(x)!=None else '',
                save_hi=str(u(b)-l(x))if u(b)!=None and l(x)!=None else ''))
        print(tag,len(rows),Counter(r['proof']for r in group),sum(r['dead']or 0 for r in group),len([r for r in group if r['native_source']]),now(),flush=True)
    return table,pairs,long
def publish_bench():
    table,pairs,tiers=rows5()
    sheet('PANEL',table);sheet('CROSS',pairs);sheet('CROSS-LAYERS',tiers)
def diagnostics():
    out=[]
    for kind in ['diff','generated/tests','generated/triples']:
        for p in sorted((J/kind).glob('*.json')):
            v=read(p);b=v['bad']
            out.append(dict(type=kind,run=p.stem,solver=v.get('backend',v.get('ver')),trials=v.get('count',v.get('total')),
                ok_actions=sum(v.get('actions',{}).values())or v.get('moves',0),issues=sum(b.values()),categories=len(b),
                example=sorted(b)[0]if b else '',at=v['at'],summary=p.relative_to(J).as_posix(),sha256=hashfile(p)))
    return out
if __name__=='__main__':
    if sys.argv[1]=='show':rows5()
    if sys.argv[1]=='publish':publish_bench()
    if sys.argv[1]=='tests':
        d=diagnostics();print(d[-1]);sheet('DIFFERENTIAL',d)
