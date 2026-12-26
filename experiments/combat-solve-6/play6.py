from wire6 import *
def one6(r,x,lab,u,mode):
    if r['role']!='reg':
        issues,g=newgame(r,x['f'],u)
        assert not issues,issues
    begin=len(u.events)
    v=record(lab,u,r,x,mode,Game6)
    v['events']=u.events[begin:]
    return v
def run6(tag,mode):
    if mode=='final':
        from lock6 import locked
        locked()
    sub=cases()
    if mode!='final':sub=[r for r in sub if r['role']!='transfer']
    data=actual(sub);lab=Host()
    try:
        for j,r in enumerate(sub):
            file=f'{mode}/{tag}/{r["case"]}.gz';pair={}
            if (Z/file).is_file():continue
            with worker(tag)as u:
                for m in ([j%2,1-j%2] if mode in ('final','proof') else [2]):
                    try:v=one6(r,data[r['entry']],lab,u,m)
                    except Exception:v=dict(error=traceback.format_exc()[-1200:])
                    pair['UDV'[m]]=v
                    if 'error'in v:break
                if 'U'in pair and 'D'in pair and 'error'not in v:same(pair['D'],pair['U'])
                save(file,pair)
                print(r['case'],r['target'],v.get('loss'),len(v.get('tape',[])),sum(q['sources']for q in v.get('quotes',[])),[z['action']for z in v.get('states',[])if z['den']in (33,32736)or z['action']>=98],v.get('error','')[-470:])
    finally:lab.close()
if __name__=='__main__':run6(*sys.argv[1:])
