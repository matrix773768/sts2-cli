"""Post-hoc diagnostics on development failures only. No cases passed back to a chooser."""
from pilotro import *
from reviewro import util
def debug(tag,lane,total):
    tasks=get('judge/hard/book.json')['rows']
    with closing(Client('judge1'))as judge,closing(Client(tag))as lab:
        for i,e in enumerate(tasks):
            if i%int(total)!=int(lane):continue
            r=e['r'];key=r['key'];dst=('cases/'if tag=='arc'else 'widecases/')+key+'.gz'
            if (OUT/dst).exists():continue
            row=get(f'judge/hard/{key}-0000.gz')
            def gap(x):return util(x[1][0])-util(x[0][0])
            col=max(range(4),key=lambda k:abs(gap(row['runs'][k])))
            serial=e['serial']+(col<<12)
            q=query(r)
            if tag=='arc':
                with conf():
                    x=judge.wide(q,cont_ss=e['ids'],serial_ss=serial,step_d=r['idx'],roll_ss=False,n_ss=1,diff_ss=True)
            else:x=get(f'cases/{key}.gz')['judge']
            assert x['menu']==e['menu']and [v[:7]for v in x['runs'][0]]==[v[:7]for v in row['runs'][col]]
            with environment():
                y=[lab.wide(q,test_ro=e['ids'],base_ro=serial,n_ro=1,v_ro=v,diff_ro=True,trace_ro=True,match_ro=True)for v in range(4)]
            assert all(z['paths']==e['menu'] for z in y)
            evidence=[]
            for j,t in enumerate(x['runs'][0]):
                g=y[2]['runs'][0][j]
                event=None
                for k,(step,observed)in enumerate(zip(t[8],g[9])):
                    path,hp_,turn=step
                    proposed,tt,h,energy,paid,note,ops=observed
                    assert h==hp_ and tt==turn
                    if k and proposed!=path:
                        menu,prices,best,mu,low=note
                        assert low==best and menu[best][0]==proposed
                        action=[v[0]for v in menu]
                        event=dict(at=k,hp=h,energy=energy,turn=turn,paid=paid,menu=menu,q=prices,mu=mu,G=proposed,b7=path,
                            included=path in action,first=any(p[0]==path[0]for p in action),ops=ops)
                        break
                evidence.append(dict(slot=e['ids'][j],strong=t[0],mu=y[0]['runs'][0][j][0],g=g[0],event=event))
            save(dst,orjson.dumps(dict(r=r,col=col,witness=evidence,judge=x,versions=y)))
            info(key,col,[(w['strong'],w['g'],w['event']and w['event']['included'])for w in evidence])
if __name__=='__main__':
    if sys.argv[1]=='run':lanes(3,'part',sys.argv[2])
    else:debug(*sys.argv[2:])
