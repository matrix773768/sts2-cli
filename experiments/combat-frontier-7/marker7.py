"""Freeze the inherited paths and record unsuccessful candidate restoration."""
from hub7 import *
def devmenu():
    rows=[]
    for r,b in panel('tune'):
        id=r['id'];filename=id+'.gz'
        base=get(W/'anchor/N'/filename)['result']['world']
        for name in ('D0','D1','D3'):
            z=get(W/'menuA'/name/filename);x=z['result'];w=x['world']
            edits=[l for l in w['search_log']if l['f6'].get('pick')]
            more=[l for l in w['search_log']if 'restore'in l['f6'].get('offer',{}).get('kinds',[])]
            picked=[l for l in edits if l['f6']['offer']['kinds'][l['f6']['pick']]=='restore']
            def fi(l):
                return (l['step'],l['f5']['commit'],l['f6']['commit'])
            difference=next((l for a,l in zip(base['search_log'],w['search_log'])if fi(a)!=fi(l)),None)
            if name=='D0':
                assert difference is None and base['tape']==w['tape']and base['settled']==w['settled']
            rows.append(dict(id=id,cell=r['cell'],mode=name,roots=len(w['search_log']),edits=len(edits),
                restored=len(more),atcap=sum(l['stats']['steps']==192 for l in more),restored_choice=len(picked),
                actual=','.join(str(l['step'])for l in picked),diff=''if not difference else difference['step'],
                elapsed=round(x['wall'],6),hp=w['settled'][0]['hp'],win=int(w['settled'][0]['win']),
                delta=w['settled'][0]['hp']-base['settled'][0]['hp']))
    return rows
def mark():
    rows=devmenu()
    table('MENU',rows)
    out={}
    for name in ('D0','D1','D3'):
        a=[x for x in rows if x['mode']==name]
        out[name]={k:sum(x[k]for x in a)for k in ('roots','edits','restored','atcap','restored_choice','elapsed','hp','win','delta')}
        out[name].update(diff=sum(x['diff']!=''for x in a),changed=[(x['id'],x['delta'])for x in a if x['delta']])
    print(out)
    stamp('PHASE1',dict(back5='32 fixed/290 roots',back6='55/487 roots/13 edits',newBatch='6802 leaves, 2729 traced steps. Full vs lean identical F0. Legacy quote max delta below 1e-6.',
        menu=out,decision='Pass compatibility. Direct restoration D on development did not deliver. Preserve D0 and re-examine with evidence beyond one boundary.'),
        [H/'build/proto1/pin.json',D/'MENU.csv',D/'INHERIT.csv',H/'matches/anchor/order.json'])
if __name__=='__main__':mark()
