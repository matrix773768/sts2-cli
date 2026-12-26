from wire7 import *
def one7(r,x,lab,u,mode):
    if PP in r['pots']:poolcheck(u,Game7(x['f']))
    begin=len(u.events)
    v=record(lab,u,r,x,mode,Game7)
    v['events']=u.events[begin:]
    return v
def run7(tag,mode):
    if mode=='final':
        from lock7 import locked
        locked()
    sub=chosen7()
    if mode!='final':sub=[r for r in sub if r['role']!='transfer']
    if tag=='core':sub=[r for r in sub if PP not in r['pots'] and r['target']!='JugglingCard']
    data=actual(sub);lab=Host()
    try:
        for j,r in enumerate(sub):
            file=f'{mode}/{tag}/{r["case"]}.gz';pair={}
            if (Z/file).is_file():continue
            with worker7(tag)as u:
                for m in ([j%2,1-j%2] if mode in ('final','proof') else [2]):
                    try:v=one7(r,data[r['entry']],lab,u,m)
                    except Exception:v=dict(error=traceback.format_exc()[-1200:])
                    pair['UDV'[m]]=v
                    if 'error'in v:break
                if 'U'in pair and 'D'in pair and 'error'not in v:same(pair['D'],pair['U'])
                save(file,pair)
                print(r['case'],r['target'],v.get('loss'),len(v.get('tape',[])),sum(q['sources']for q in v.get('quotes',[])),[z['action']for z in v.get('states',[])if z['den']in (33,32736,4896)or z['action']>=98],v.get('error','')[-470:])
    finally:lab.close()
if __name__=='__main__':run7(*sys.argv[1:])
