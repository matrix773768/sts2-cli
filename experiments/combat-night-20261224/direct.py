"""Compare the two 256 arms directly; split development/exposure history.
Run only on the already published, frozen fixed-panel records, never generating new outcomes."""
from nbase import *
from ncp import csvtext
import panelstats as ps,pairedmirror as pm
import numpy as np
def profile(table,a,b,tag):
    same=[];total=0;stats=defaultdict(list)
    for i,t in table.items():
        left=t[a];right=t[b]
        assert all(left[k]==right[k]for k in ('entry','master','j','cell','origin','entry_hp','donor_win'))
        total+=1
        if not left['full']or not right['full']:continue
        z=ps.row(left,right)
        assert z['hp']==right['end']-left['end']
        assert z['rescued_net']==int(bool(right['end']))-int(bool(left['end']))
        same.append(z)
        names=['all',z['cell'],z['origin'],z['origin']+('/prior_win'if z['donor_win']else'/prior_death'),
            'old1024'if i<=1024 else 'next1024'if i<=2048 else'f5_only'if i<=8192 else'f6_only','run/'+left['origin_run']+'/'+right['origin_run']]
        if i>2048:names.append('new_after_lock')
        for key in names:stats[key].append(z)
    rows=[];intervals={}
    for k,x in sorted(stats.items()):
        fields=ps.pair_group(x)
        block=dict(study=tag,base=a,test=b,slice=k,**fields,low=None,high=None,world=None,world_low=None,world_high=None,
            win_low=None,win_high=None,item_low=None,item_high=None)
        if k in ('all','f5_only','f6_only','new_after_lock') and len({r['cell'] for r in x})==8:
            worlds=[r['master']for r in x];cell=[r['cell']for r in x]
            v=ps.aggregate(worlds,cell,np.asarray([[r[u]for u in ps.DELTAS]for r in x]),241225+len(x),4096)
            assert v['n']==len(x)and not v['main_empty']
            hp=[r['hp']for r in x]
            pm.replicate(worlds,cell,hp,v,v['seed'],v['draws'])
            block['world']=v['world']['hp']
            block['low'],block['high']=v['intervals']['main']['hp']
            block['world_low'],block['world_high']=v['intervals']['world']['hp']
            block['win_low'],block['win_high']=v['intervals']['main']['rescued_net']
            block['item_low'],block['item_high']=v['intervals']['main']['saved_potions']
            intervals[k]=v
        rows.append(block)
    print(tag,a,b,'missing',total-len(same),'hp',*[round(intervals['all']['main']['hp'],4),intervals['all']['intervals']['main']['hp']])
    return rows,dict(missing=total-len(same),intervals=intervals)
def tab():
    hits=[];refs={}
    for tag in ('f5','f6'):
        p=T/'fixed'/tag
        assert read(p/'paired/independent.json')['inputs']==fh(p/'paired/main.json')
        tbl,spec=pm.readcache(p)
        lock=read(T/'root-freeze.json')['fixed'][tag]
        assert set(spec['arms'])==set(lock['arms'])and len(tbl)==lock['size']
        pairs=[('N256m29','N256m36b96'),('N256m29','N384m10')]
        if tag=='f6':pairs+=[('P',s)for s in lock['arms'][1:]]
        if tag=='f5':pairs+=[('P','W'),('W','N2048m29')]
        ledger={}
        for a,b in pairs:
            z,bounds=profile(tbl,a,b,tag)
            hits.extend(z);ledger[a+'-'+b]=bounds
        refs[tag]=dict(cold=fh(p/'paired/independent.json'),results=fh(p/'matrix.gz'),comparisons=ledger)
        del tbl
    rates=put(D/'DIRECT.csv',csvtext(hits))
    put(D/'DIRECT.json',dict(groups=refs,ledger=rates,reader=fh(Path(__file__)),
        reason='Equal width queue comparison and fixed prefix changes. Main result still the registered full panel. 1-based rank. Suffix is an exposure sensitivity, not a new independent sample.'))
if __name__=='__main__':tab()
