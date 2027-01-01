"""Discover legal relation and challenge prefixes, no scoring feedback."""
from law12 import *
def kind(b,zone):return [c['kind']for c in b[zone]]
def changes(a,b):
    before=[valid(e)for e in a['enemies']]
    after=[valid(e)for e in b['enemies']]
    return [a['enemies'][j]['kind'] for j in range(len(before))if before[j] and (len(after)<=j or not after[j])]
def phase(a,b):
    x=a['enemies'];y=b['enemies']
    if len(x)!=len(y) or any(v['kind']!=u['kind']or not valid(v)and valid(u)for v,u in zip(x,y)):return 'new'
    if any('Asleep' in dict(v['powers'])and 'Asleep'not in dict(u['powers'])for v,u in zip(x,y)):return 'wake'
    return ''
def run():
    counts=Counter();samples=defaultdict(dict);pending=Counter();modes=Counter()
    labels={r['root']:r for r in read(W/'labels/dev.gz')}
    for file in sorted((W/'natural/dev').glob('*.gz')):
        v=read(file);tape=v['tape'];k=v['id']
        def add(key,n,a,b,seq,j=None):
            if len(samples[key])<40:
                q=sig(a);u=samples[key]
                if q not in u:u[q]=[k,seq,j,sig(b)if b else 'terminal',n]
        tl=v['full']['trail']
        for i,(u,w)in enumerate(zip(tl,tl[1:])):
            a=u['b'];b=w['b']
            if kind(a,'top'):counts['hasTop']+=1
            if phase(a,b):add('phase',phase(a,b),a,b,tape[:i],tape[i:i+1])
            if u['cuts']and w['m']and not b['choice']:
                add('next','D',a,b,tape[:i],tape[i:i+2])
            if a['choice']:pending[str(a['choice'])[:23]]+=1
            if any(dict(a['powers']).get(z,0)>0 and not dict(b['powers']).get(z)for z in ('Vigor','Strength','DemonForm')):add('expiry','power',a,b,tape[:i],tape[i:i+1])
        for r in v['records']:
            f=r['nodes'];start=f[0]['b'];ref=sig(start);pre=tape[:r['start']];paths=[[]];played=[0]
            for j,x in enumerate(f[1:],1):
                pr=x['p'];u=f[pr];a=u['b'];b=x.get('b')
                word=action(a,u['m'][x['a']]);paths.append(paths[pr]+[x['a']]);played.append(played[pr]+int(bool(word)))
                if a['choice']and b:
                    add('pending',str(a['choice'])[:30],a,b,pre+paths[pr],[x['a']])
                    if kind(b,'top') and len(b['discard'])<len(a['discard']):
                        add('retrieve',kind(b,'top')[0],a,b,pre+paths[pr],[x['a']])
                if x.get('end',0)>0:add('kill','win',start,None,pre,paths[j])
                if not b:continue
                if phase(a,b):add('phase',phase(a,b),a,b,pre+paths[pr],[x['a']])
                if x.get('draws')or kind(a,'top')!=kind(b,'top'):
                    counts['drawKnown'if x.get('draws')else 'topChange']+=1
                    if x.get('draws')and a['top']:add('ordered',word,a,b,pre+paths[pr],[x['a']])
                    if b['top']and not a['top']and any(c['kind']in ('PommelStrike','ShrugItOff','BattleTrance')for c in b['hand']):
                        add('ready',kind(b,'top')[0],a,b,pre+paths[pr],[x['a']])
                if len([1 for e in a['enemies']if valid(e)])>=2 and changes(a,b):
                    add('targets',changes(a,b),a,b,pre+paths[pr],[x['a']])
                    if pressure(a)!=pressure(b):add('pressure',changes(a,b),a,b,pre+paths[pr],[x['a']])
                if any(c['cost']!=c['base_cost'] for c in a['hand']+b['hand']) and any(c['block']for c in a['hand']):
                    add('cost',word,a,b,pre+paths[pr],[x['a']])
                if b['energy']==a['energy'] and word and any(c['block']for c in a['hand']):
                    add('saving',word,a,b,pre+paths[pr],[x['a']])
            for j,z in enumerate(labels[ref]['rows']):
                if z['status']=='solved'and min(played[i]for i in z['hits'])>=3:
                    add('three',j,start,f[z['best']].get('b'),pre,paths[z['best']])
    print(counts,pending)
    info={k:list(d.values())for k,d in samples.items()}
    print({k:len(v)for k,v in info.items()})
    save(W/'review/discovery.gz',info)
if __name__=='__main__':run()
