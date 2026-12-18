"""An independent forward decision audit. No search, training or access to unexecuted chance outcomes."""
from entry1 import *
from observe import paths
import math
from copy import deepcopy
def replay(qry,entry,prior):
    def draw(*parts):return int(key('explore',entry,*parts)[:13],16)/(2**52)
    def mass(label):
        med=prior['med'][int(label.startswith('id/'))]
        return np.clip(((med+10)/(prior['counts'].get(label,0)+10))**.5,.5,3.).item()
    def choose(labels,r):
        tags1=sorted(labels);w=np.array([mass(x) for x in tags1]);return tags1[int(np.searchsorted(w.cumsum(),r*w.sum(),side='right'))]
    def marked(cards):return {tag for _,c,*_ in cards for tag in tags(c)}
    tested=defaultdict(set);previous=set();target=None;changes=[];opps=Counter();choices=Counter()
    wait=1+(draw('start')>=.6)+(draw('start')>=.9);end=wait+2;prior_turn=0
    for q,score in qry:
        t=q['turn'];i=q['ce1'];seq=q['full']+q['prefix'];n=len(q['full'])
        assert wait<=t<=end and t>prior_turn
        old=q['original']
        was=q['paths'][seq.index(old)] if old in q['full'] else [r for r in q['play'] if r[0]==old[0]]
        if was is None:continue
        choices1=defaultdict(set);baseline=marked(was)
        for j,cards in enumerate(q['paths']):
            if not cards or not seq[j]:continue
            m=min(len(seq[j]),len(old))
            if seq[j][:m]==old[:m]:continue
            if j<n and q['exits'][j] and False in q['exits']:continue
            for k in marked(cards)-baseline:choices1[k].add(j)
        if not choices1:continue
        opps.update(sorted(choices1))
        if target is None:
            offered=set(choices1)-tested[t];tested[t].update(offered)
            if not offered:continue
            if draw(i,'activate')>=1.-math.exp(-.45*max(map(mass,offered))):continue
            ids={k for k in offered if k.startswith('id/')};families=offered-ids
            either=(ids or families) if draw(i,'channel')>=.8 else (families or ids)
            label=target=choose(either,draw(i,'label'))
            end=t+(draw('span')>=.5)+(draw('span')>=.8)
        else:
            tag=target.split('/')[0]
            if tag=='id':continue
            rows={k for k in choices1 if k.startswith(tag+'/')}
            if not rows:continue
            remaining=rows-previous-{tag+'/setup'}
            label=choose(remaining or rows,draw(i,'extend'))
        yes=sorted(k for k in choices1[label] if k<n and score)
        blind=choices1[label].difference(yes)
        if yes and (not blind or draw(i,'route')<.5):ix=sorted(yes,key=lambda j:(-score[j],j))[0]
        else:
            rank={a:p for p,a in enumerate(q['rank'])}
            ix=min(blind,key=lambda j:(rank.get(seq[j][0],999),key('tie',entry,i,seq[j]),j))
        changes.append((i,t,label,ix,seq[ix]));prior_turn=t;previous.add(label);choices[label]+=1
    return changes,opps,choices,wait,end
def audit(x,r,prior):
    w=x['answer']['world'];tr=x['trace'];ctrl=x['policy'];msgs=[]
    bystep={v['step']:v for v in w['search_log']}
    for z in ctrl['records']:
        i=z['step'];q=z['q'];v=bystep[i];row=tr['rows'][i]
        assert set(q)=={'original','full','prefix','play','paths','rank','ce1','turn','exits'}
        assert q['ce1']==i and q['turn']==row['turn']
        assert q['paths']==row['paths'] and q['full']+q['prefix']==paths(v)
        for path,bind in zip(q['full']+q['prefix'],q['paths']):
            assert bind==None or all(0<=c[0]<len(path) for c in bind)
        msgs.append((q,v.get('scores')))
    changes,opps,choices,J,stop=replay(msgs,r['entry'],prior)
    assert (J,stop)==(r['J'],r['end'])
    expected=[(z['step'],z['t'],z['tag'],z['selected'],z['action']) for z in ctrl['records'] if z['selected']>=0]
    assert changes==expected
    assert [(s,t,l,seq) for s,t,l,i,seq in changes]==[(z['step'],z['turn'],z['tag'],z['path']) for z in r['actions']]
    assert [v['step'] for v in w['search_log'] if 'ce1' in v]==[v[0] for v in changes]
    assert opps==Counter(label for z in ctrl['records'] for label in z['keys'])
    return changes,opps,choices
def main():
    safe();gc.disable();p=Z/'main';prior=read(Z/'prior.json');a=Counter();b=Counter();n=0;reveals=[];hits=Counter()
    for r in load(read(p/'checked.json')['readout']):
        if not r['explore']:continue
        x=load(r['packet']);w=x['answer']['world'];q=x['policy'];d,offer,ch=audit(x,r,prior)
        a+=offer;b+=ch;n+=1
        for s,t,tag,i,seq in d:
            rec=next(z for z in q['records'] if z['step']==s)
            if rec['channel']!='barrier':continue
            j=s+len(seq)
            if j==len(w['tape']):hits['terminal']+=1;continue
            hits['next']+=1
            if not any(v['step']==j for v in w['search_log']):hits['forced']+=1;continue
            hits['rerooted']+=1
            if len(reveals)<6:
                # The post-reveal hand and the entire remaining stream are replaceable.
                y=deepcopy(x)
                y['trace']['rows'][j]['hand']=[['unseen']]
                y['trace']['rows']=y['trace']['rows'][:j]
                y['policy']['records']=[v for v in y['policy']['records'] if v['step']<=s]
                y['answer']['world']['search_log']=[v for v in w['search_log'] if v['step']<=s]
                y['answer']['world']['tape']=w['tape'][:j]+[-999]
                prefix=[(z['q'],next(v for v in w['search_log'] if v['step']==z['step']).get('scores')) for z in y['policy']['records']]
                assert replay(prefix,r['entry'],prior)[0]==[v for v in d if v[0]<=s]
                reveals.append([r['unit'],s,j,tag])
    rows=list(csv.DictReader((L/'mechanisms.csv').open(encoding='utf8')))
    for r in rows:
        if r['by']=='label':
            assert int(r['offered'])==a[r['value']] and int(r['fragments'] or 0)==b[r['value']]
    assert n==448 and sum(b.values())==267 and hits['rerooted']>=6
    old=obj(CD/'two/worlds/76080b2fefeca631d28b.json.gz')
    hand=old['answer']['world']['settled'][0]
    top=[z['kind'] for z in dict(hand['cs'])[25]['top']]
    assert top==['Bolas']
    good=Counter();primary=Counter()
    for r in load(read(p/'checked.json')['readout']):
        a1=load(r['packet'])['answer']
        cs=a1['world']['settled'][0]['cs']
        good['visible_C']+=sum(bool(y['top']) for _,y in cs)
        for q in a1['info']['b_receipts']:
            assert all(z['verified'] for z in q['samples'])
            for z in q['samples']:
                if z['status']=='FirstC' and z['first_c']['board'].get('top'):good['first_C_top']+=1
        if r['explore']:
            primary.update(r['reasons'])
    emit('lineage.json',dict(total=n,labels=a,chosen=b,reasons=primary,reveal=hits,tests=reveals,old_rejected_top=top,known=good))
    print(n,hits,good,flush=True)
if __name__=='__main__':main()
