from context25 import *
from reverse25 import *
def run(tag,build):
    import hunter
    folder=spec(tag,build,dict(scope='engineering fixtures only'))
    initialize(folder);b,force,pub,source,old=hunter.cp()
    targets=hunter.cases();res={}
    for line in targets:
        seq=hunter.path(line);a=battle(b,dict(eng.P,tx_force=force+seq,nframes=True))
        f,=a['world']['settled']
        assert a['world']['night'][4]==pub and f['hp']==64 and f['win']
        assert all(x[2].startswith('PlayCard')for x in f['actions'][4:])
        res[line]=dict(seq=seq,receipt=emit(folder/(line+'.gz'),a),hp=f['hp'])
    for label,cfg in [('P',eng.P),('W',width()),('Goal',dict(policy('N192m3'),lethal_goal=45)),('S0',dict(policy('N192m2'),ntie=True))]:
        a=battle(b,dict(cfg,nframes=True,tx_force=force))
        z=head(a);seq=nd.path(z,a['world'])
        res[label]=dict(found=[k for k in targets if any(o['actions']==hunter.path(k)for o in z['options'])],
            selected=seq,executed=a['world']['tape'][len(force):],receipt=emit(folder/(label+'.gz'),a))
    import brotli
    parent=eng.base.Q/'runs/Droot'
    obj=parent/'private/427-source.br';idx=read(parent/'row/427-source.json')
    assert fh(obj)==idx['digest']
    a=orjson.loads(brotli.decompress(obj.read_bytes()))['data'][0];w=a['world']
    assert a['status']=='ActionLimit'
    e=w['ov_fights'][-1];n=e['step'];assert n==335
    obs={q['step']:q for q in w['por']['public']};v=obs[n]['board']
    expect=dict(act=e['entry']['act'],enc=e['enc'],floor=e['floor'],room=e['room'],boss=0,entry=v['hp'],
        before=[v['max_hp'],v['gold'],v['relics'],v['potions']],entry_step=n)
    b=dict(expect,seed=a['seed'],public=e['entry'],prefix=w['tape'][:n],expected=expect,idx=14)
    z=w['search_log'][-1];j=z['step']
    u=cut(b,dict(eng.P,tx_force=w['tape'][n:j]))
    f=head(u);wins=[q for q in f['options']if q['end'].get('terminal') and q['end']['hp']==71]
    assert wins and f['options']==z['options'] and commitment(f)[0]==w['tape'][j]
    res['stall']=dict(j=j,found=len(wins),observed=commitment(f),first_win=wins[0]['actions'],
         board=obs[j]['board']['hp'],receipt=emit(folder/'stall.gz',u),ref=idx['digest'])
    res['toy']=fixtures()
    emit(folder/'checks.json',res);print(res)
if __name__=='__main__':run(*sys.argv[1:])
