"""Pair the first divergent comparison, then describe actual downstream outcomes separately."""
from lab10 import *
import gc,orjson,re
import numpy as np,base64,zlib
def get(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
def describe(proof,j,n):
    u=proof['native'];steps=u['proof']['binding']['actions'];frames=proof['frames']
    words=[]
    for h in range(j,j+n):
        a=steps[h]
        if mt:=re.search('hand_idx: ([0-9]+)',a):
            c=frames[h]['board']['hand'][int(mt[1])]
            target=re.search(r'target: Some\(([0-9]+)\)',a)
            a=c['kind']+'+'*c['level']+('@'+target[1]if target else '')
        elif mt:=re.search('potion_slot: ([0-9]+)',a):
            b=frames[h]['board'];a='Drink '+str(b['potions'])+' '+mt[1]
        words.append(a)
    pay=sum(max(0,x-y)for f in frames[j+1:j+1+n]for x,y in f['paid'])
    return '/'.join(words),pay
def tally():
    gc.disable()
    stats=[];changes=[]
    allcost=defaultdict(Counter)
    for ix,(r,b)in enumerate(get(H/'confirm.gz')):
        key=r['id'];v=get(W/'review'/(key+'.gz'))
        pr={a['mode']:v['witness'][a['shared']]for a in v['rows']}
        notes={}
        for m in ['Plan','N0','N1','N2']:
            first=get(W/'forward'/m/(key+'.gz'))['result']
            notes[m]=first['world']
            if m=='Plan':continue
            for n,y in enumerate([first,get(W/'backward'/m/(key+'.gz'))['result']]):
                item=allcost[m,n]
                item['wall']+=y['outer7'];item['inner']+=y['inner7']*1e9
                for a in y['world']['search_log']:
                    f=a['f6'];z=f.get('result7',{}).get('neural10')
                    item['roots']+=1;item['menu']+=f.get('menu_ns',0)
                    if not z:
                        item['skip_'+f.get('result7',{}).get('reason',f.get('outcome','single'))]+=1
                        continue
                    item['invoked']+=1;item['flip']+=int(z['previous']!=f['pick'])
                    for name in ('pack_ns','plan_ns','transfer_ns','features_ns','network_ns','record_ns','miss','calls'):item[name]+=z[name]
                    item['offered']+=len(z['words'])
                    if m=='N0':continue
                    x=np.frombuffer(zlib.decompress(base64.b64decode(z['vector'])),dtype=np.float32).reshape(-1,783)
                    coverage=x[:,654]==1
                    item['candidateQuote']+=int(sum(coverage))
                    item['chosenQuote']+=int(coverage[f['pick']])
                    item['full'if coverage.all()else 'partial'if coverage.any()else 'empty']+=1
        for ref in ('Plan','N1'):
            new=notes['N2'];base=notes[ref];difference=False
            for l,t in zip(new['search_log'],base['search_log']):
                j=l['step'];assert t['step']==j and new['tape'][:j]==base['tape'][:j]
                f=l['f6'];p=t['f6'];a=f.get('result7',{});q=p.get('result7',{})
                assert f.get('offer',{}).get('words')==p.get('offer',{}).get('words')and a.get('values')==q.get('values')
                if f.get('pick')==p.get('pick'):continue
                z=a['neural10'];i=f['pick'];h=p['pick'];words=z['words']
                assert h==(z['previous']if ref=='Plan'else q['pick'])
                x=np.frombuffer(zlib.decompress(base64.b64decode(z['vector'])),dtype=np.float32).reshape(-1,783)
                sameFirst=words[i][0]==words[h][0]
                y,u=describe(pr['N2'],j,len(words[i]));w,k=describe(pr[ref],j,len(words[h]))
                left,right=pr['N2']['native'],pr[ref]['native'];board=pr[ref]['frames'][j]['board']
                assert board==pr['N2']['frames'][j]['board']
                tags=[x['kind'].split('"')[1]for x in board['enemies']if x['hp']>0]
                ends=lambda m:max(v.get('board',{}).get('turn',0)for v in pr[m]['frames'])
                changes.append(dict(id=key,ref=ref,cell=r['cell'],turn=l['turn'],at=j,hp=board['hp'],enemies='/'.join(tags),
                    offered=len(words),sameFirst=int(sameFirst),new=i,old=h,newAction=y,oldAction=w,newPaid=u,oldPaid=k,
                    oldEstimate=a['values'][i]-a['values'][h] if None not in (a['values'][i],a['values'][h])else '',
                    neural=z['values'][i]-z['values'][h],support=int(np.all(x[:,654]==1)),traces=int(np.count_nonzero(x[:,661])),
                    newPotions=left['drink'],oldPotions=right['drink'],newTurns=ends('N2'),oldTurns=ends(ref),
                    newHP=left['settled'],oldHP=right['settled'],delta=left['settled']-right['settled']))
                difference=True;break
            if not difference:assert new['tape']==base['tape']
        if ix%40==0:print(ix,len(changes),flush=True)
    for (m,n),v in allcost.items():
        assert v['invoked']+sum(g for k,g in v.items()if k.startswith('skip_'))==v['roots']
        assert v['transfer_ns']<=v['plan_ns']
        stats.append(dict(arm=m,passNo=n+1,**{k:v[k]for k in ('wall','inner','menu','roots','invoked','flip',
            'offered','candidateQuote','chosenQuote','full','partial','empty','skip_win','skip_single','skip_alone','skip_incomplete','skip_none',
            'calls','miss','pack_ns','plan_ns','transfer_ns','features_ns','network_ns','record_ns')}))
    table('FORK',changes);table('WALL-NS',stats)
    for ref in ('Plan','N1'):
        vals=[a for a in changes if a['ref']==ref]
        print(ref,len(vals),min(vals,key=lambda x:x['delta'])['id'])
if __name__=='__main__':tally()
