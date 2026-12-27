"""Cold reader. Reopen the authorized prefix, decode native actions, deep-check
the selected math path without the online filter, sample an unchosen edge."""
from timed8 import locked as timed_rows
from roll8 import *
from drive_ss import Host
from collections import Counter
from fractions import Fraction
import traceback,hashlib,re
def replay(reader,r,x,z):
    t=z['tape']
    assert len(t)>0 and z['clock']['wall']>0
    reader.load(x,r)
    seq=reader(**x['request'],actions=t)
    if z['arm'] not in ('P','W'):
        full=z['full']
        assert full['fingerprint']==sha(raw(seq))
        assert full['init']==sha(raw(seq[0]['board']))
        assert full['paid']==[f['paid']for f in seq[1:]]
    else:assert z['proof'] and z['steps']>=0
    for k in ('prior_skills','prior_exhaust','prior_turns'):
        if k in x['request']:seq[0][k]=x['request'][k]
    assert len(seq)==len(t)+1 and 'board'not in seq[-1]
    assert seq[0]==x['f']and r['public']==sha(raw(seq[0]))
    assert z['hashes']==[sha(raw(f))for f in seq]
    moves=[];bills=[]
    for prev,nxt,j in zip(seq[:-1],seq[1:],t,strict=True):
        assert nxt['index']==j and 0<=j<len(prev['detail'])
        moves.append(prev['detail'][j])
        bills.append(sum(before-after for before,after in nxt['paid']if before>after))
    if 'moves'in z:assert z['moves']==moves
    assert z['bills']==bills and sum(bills)==z['loss']
    assert z['drink']==sum(x.startswith('DrinkPotion')for x in moves)
    assert z['discard']==sum(x.startswith('DiscardPotion')for x in moves)
    assert z['settled']==seq[-1]['settled']and bool(z['death'])==(seq[-1]['settled']==0)
    return seq
def effect(f,index):
    s=f['detail'][index];b=f['board']
    if s.startswith('PlayCard'):
        c=b['hand'][int(re.search(r'[0-9]+',s).group())]
        return 'play.'+c['kind']+('+' if c['level']else '')
    if s.startswith('DrinkPotion'):return 'drink.'+b['potions'][int(re.search(r'potion_slot: ([0-9]+)',s).group(1))]
    if s.startswith('CombatResolveChoice'):return 'pick.'+b['choice']['kind']
    return s.split()[0]
def variation(reader,u,r,x,seq,z,skip):
    # Deterministic sampling by position and action ID. Never condition on the
    # outcome. Each trial starts afresh. Selected row is already sealed on disk.
    g=Game8(restored(r,seq[0]));s=g.init
    candidates=[]
    for j,(f,nf,a,i)in enumerate(zip(seq[:-1],seq[1:],z['codes'],z['tape'],strict=True)):
        menu=compare8(g,s,u,f)
        for b,idb in sorted(menu.items()):
            if b!=a and idb!=i:
                priority=(b==0 or b in (83,91),not bool(s[27]),not f['detail'][idb].startswith('DrinkPotion'),(j*67+b*23+skip)%137)
                candidates.append((priority,j,b,idb,s))
        if s[27] and candidates:break
        if j>=4:break
        s,_,_,_=edge8(g,s,a,u,f['board']['hp'],nf)
    if not candidates:return None
    _,j,a,i,s=min(candidates,key=lambda t:t[0])
    reader.load(x,r)
    t=reader(**x['request'],actions=z['tape'][:j]+[i])
    assert t[j+1]['index']==i and len(t)==j+2 and t[j]['board']==seq[j]['board']
    y,c,w,d=edge8(g,s,a,u,t[j]['board']['hp'],t[-1])
    if y is not None:assert compare8(g,y,u,t[-1])
    return [j,a,i,effect(t[j],i),c,str(w),str(d),sha(raw(t[-1]))]
def material(q):return {k:v for k,v in q.items()if k!='ns'}
def audit(reader,u,r,x,z,seq,full,j,samples):
    g=Game8(restored(r,seq[0]));s=g.init
    fired=Counter();observed=[];walk=0;score=0
    verified=0;h=hashlib.sha256()
    assert z['off']==0 and z['paid']==z['bills']
    for stage,q in enumerate(z['quotes']):
        arg=BUDGET[z['arm']]
        assert q['args']==list(arg) and q['path']and q['best']<q['roots']
        assert q['trials']==q['closed']+q['open']==sum(c['n']for c in q['choices'])
        selected=q['choices'][q['best']]
        assert selected['path']==q['path']
        if full:
            checkq,_=quote(g,s,u,z['arm'],stage)
            assert raw(material(checkq))==raw(material(q)),[k for k in material(checkq)if raw(checkq[k])!=raw(q[k])]
            verified+=1
        for pos,a in enumerate(q['path']):
            prev,nxt=seq[walk:walk+2]
            legal=compare8(g,s,u,prev)
            assert a==z['codes'][walk]and legal[a]==z['tape'][walk]
            assert prev['board']['turn']==z['turns'][walk]
            fired[effect(prev,legal[a])]+=1
            h.update(raw([list(map(str,s)),sorted(legal.items()),a]))
            y,c,w,d=edge8(g,s,a,u,prev['board']['hp'],nxt)
            assert c==z['bills'][walk] and 0<w<=d
            p,k=z['law'][walk];assert Fraction(w,d)==Fraction(p,k)
            score+=c
            if pos+1<len(q['path']):assert y is not None and w==d
            elif y is not None and full and samples and d>1:
                # Only use a single-law boundary. Stampede and returned damage
                # can hide an additional physical transition before control.
                skip=(s[79]==2 or a==0 and s[79]==1 or s[290]>0 or s[356] or s[185] or
                      g.enemy==140 or (a in (82,87)and 43 in (s[29],s[161]))or a==0 and s[27])
                if not skip and selected['n']>0:
                    den,mass,k,hits=map(int,u.call(g,'sampled',s,a,selected['n'],arg[3],arg[4],*y))
                    assert 0<mass<=den and k>0 and 0<=hits<=selected['n']
                    tested=selected['n']
                    if arg[-1] in (192,202,212)and (q.get('replay',{}).get('compare')or q.get('replay',{}).get('states')):
                        # Even if the screen stopped early, count the entire
                        # independent 48-ticket batch as potentially seen.
                        d2,m2,k2,h2=map(int,u.call(g,'sampled',s,a,48,0x38d137,12,*y))
                        assert d2==den and k2>0 and 0<=h2<=48
                        hits+=h2;tested+=48
                    if den==d and (hits or mass<den):
                        assert stage+1<len(z['quotes'])
                        observed.append([stage,walk,tested,hits,str(mass),str(den),str(w),k])
            walk+=1;s=y
    assert score==z['loss']and walk==len(z['codes'])==len(z['tape'])and s is None
    return dict(digest=h.hexdigest(),replayed=verified,fired=dict(fired),observed=observed,steps=walk)
def run(label,version='cold',limit='99999',samples='1'):
    bind8()
    tag,arm,taken,rows=timed_rows(label)
    reader=Host();start=NS()
    try:
        with worker8(tag)as u:
            indices=[j for j in range(1,len(rows))if (Z/f'paired/{label}/{j}.gz').is_file()
                     and not (Z/f'cold/{version}/{label}/{j}.gz').exists()][:int(limit)]
            count=fails=side=steps=0
            print('audit',tag,label,version,len(indices),timestamp(),flush=True)
            for i in range(0,len(indices),96):
                chunk=indices[i:i+96];data=actual([rows[j]for j in chunk])
                for j in chunk:
                    r=rows[j];x=data[r['entry']];p=Z/f'paired/{label}/{j}.gz'
                    record=read(p);assert record['key']==key(r) and record['tag']==tag
                    out=dict(key=key(r),record=hashfile(p),arms={},repeated={})
                    for sub,kout in [('results','arms'),('repeat','repeated')]:
                        for k,z in record.get(sub,{}).items():
                            result={}
                            try:
                                assert k==z['arm']and not z.get('error')
                                seq=replay(reader,r,x,z)
                                result.update(receipt=sha(raw(seq)),count=len(seq)-1)
                                if k==arm:
                                    full=sub=='results'and (label!='balance'or j%64==1)
                                    result.update(audit(reader,u,r,x,z,seq,full,j,int(samples)))
                                    if sub=='results'and (label!='balance'or j%16==1):
                                        result['side']=variation(reader,u,r,x,seq,z,j)
                                        side+=int(result['side']is not None)
                                    steps+=result['steps']
                                result.update(ok=True)
                            except Exception:
                                result.update(ok=False,error=traceback.format_exc()[-1500:])
                                if u.p.poll()is not None:u.__init__(tag)
                                if fails<12:print(j,sub,k,result['error'][-280:],flush=True)
                                fails+=1
                            out[kout][k]=result
                    save(f'cold/{version}/{label}/{j}.gz',out)
                    count+=1
                    if count%64==0 or j==indices[-1]:print('audited',count,j,fails,side,steps,round((NS()-start)/1e9,2),timestamp(),flush=True)
    finally:reader.close()
if __name__=='__main__':run(*sys.argv[1:])
