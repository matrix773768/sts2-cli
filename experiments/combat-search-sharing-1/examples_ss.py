"""Export small numerical exhibits with no world seeds, snapshots or future labels."""
from traceledger import *
import json,csv,runpy
def vals(name):
    return list(csv.DictReader((DOC/(name+'.csv')).read_text('utf8').splitlines()))
def emit(keys,tag):
    z=[q for q in vals('HC_DETAIL')if q['a']=='hf@2@2'and q['b']=='hf@12@2']
    observations={q['key']:q for q in z}
    if tag=='devcases':
        observations={r['key']:r for r in get('score/cases-paired.gz')if r['name']=='w21312@12@2'}
    exports=[]
    for key in keys:
        run=get(f'case/{tag}/{key}.gz')
        data=get('detail/'+run['series']+'/'+key+'.gz')
        array=data['trace']['tree'];parts=data['s']['details'];records=ledger(data)
        xs={k:policy(array,k)for k in (2,12)}
        menu0=menu(data);seen=parts[0]
        tab='hm'if tag!='devcases'else'em'
        table=get(f'matrix/{tab}/{key}.gz')['table']
        assert table['menu']==menu0
        board=get('base/'+data['r']['id']+'.gz')['result']['entry']['enc']
        arms=[]
        for j,(paid,b,v,lb,hi,term,edges)in enumerate(array[0][-1]):
            items=[];t=data['s']['menu'][j]
            for w,p,via,initial,k,*_ in edges:
                low=0.;high=0.;dirty=False;done=False
                value={str(y):initial*.001 for y in xs}
                pub={}
                if k>=0:
                    a=array[k][-1]
                    low=min(row[3]for row in a)*.001
                    high=min(row[4]if row[4]!=None else math.inf for row in a)*.001
                    dirty=any(bool(row[-1])for row in a)
                    done=dirty and all(row[-1]or row[-2]for row in a)
                    pub=dict(hand=parts[k]['hand'],hp=parts[k]['hp'],energy=parts[k]['energy'],turn=parts[k]['turn'],threat=parts[k]['threat'])
                    for y,(chosen,bills,_)in xs.items():
                        value[str(y)]=bills[k][chosen[k]]/1000.
                    if done:pub.update(best=parts[k]['paths'][xs[12][0][k]][1])
                items.append(dict(node=k,p=p,proxy=w-p,via=via/1000.,base=initial/1000.,ready=done,
                     receive=not dirty and low+1.e-11<high,low=low,high=high if math.isfinite(high)else None,value=value,**pub))
            arms.append(dict(id=j,spent=paid,base=b/1000.,terminal_win=t[5]and t[6]>0,
                       path=seen['paths'][j][1],bindings=seen['paths'][j][2],children=items))
        metrics=observations[key]
        outcome={}
        for name in ('same','sibling'):
            row=run['live'][name];direct=row['summary'];forced=run['b7'][str(row['j'])]
            outcome[name]=dict(commit=row['j'],settled=direct['hp'],paid=direct['paid'],won=direct['won'],
                drink=direct['drink'],one_ms=fmt(row['ns']/1e6),fight_ms=fmt(row['wall']/1e6),b7=forced['hp'],b7paid=forced['paid'])
        outcome['du']=float(metrics['du'if tag!='devcases'else'delta'])
        outcome['se']=float(metrics['se'])
        if tag!='devcases':outcome['book']=float(metrics['book'])
        if tag=='spotcases':
            fresh=next(x for x in get('score/spot-paired.gz') if x['name']=='hf@12@2'and x['key']==key)
            assert fresh['n']==160 and not fresh['bad']
            outcome['extra']={k:fresh[k]for k in ('n','delta','se','hp','rescue','lose','por_delta','por_se')}
        ex=dict(key=key,enc=board,public={k:seen[k]for k in ['hp','turn','hand','energy','threat']},arms=arms,
            stages=[t[0]for t in table['stages'][:3]],
            expected={str(m):dict(initial=records[m][1],commit=records[m][2],quotes=records[m][3])for m in (2,12)},
            outcome=outcome)
        exports.append(ex)
        print(key,ex['public'],outcome)
    demo=runpy.run_path(str(HOME/'demo.py'),run_name='demo_ss')
    demo['run'](exports)
    export({'devcases':'PILOT.json','heldcases':'EXAMPLE.json','spotcases':'SPOT.json'}[tag],orjson.dumps(exports)+b'\n')
if __name__=='__main__':emit(sys.argv[2].split(','),sys.argv[1])
