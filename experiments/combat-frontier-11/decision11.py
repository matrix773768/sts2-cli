"""Exploratory only. All first divergences, irrespective of direction. Never used for selection."""
from tickets11 import producer
from source11 import *
from swap_f6 import paired
from data11 import process
import re
def trace(obs,r,step,word):
    full=obs['frames'];t=obs['native']['tape']
    assert t[step:step+len(word)]==word
    return describe(full,step,word)
def describe(full,step,word):
    cards=[]
    for j,act in enumerate(word):
        f=full[step+j];binding=f['detail'][act];card=binding
        if binding.startswith('PlayCard'):
            idx=int(binding.split('hand_idx: ')[1].split(',')[0])
            v=f['board']['hand'][idx]
            card=v['kind']+('+'if v['level']else '')+('@'+re.search(r'Some\((\d+)\)',binding)[1]if 'Some('in binding else '')
        cards.append(card)
    return '/'.join(cards)
def prepare():
    verify('PICKS');seq=[];info=[];witness=[];K=Counter()
    for i,(r,b)in enumerate(read(H/'panel-hard.gz')):
        k=r['id']
        def world(m):return read(W/('forward'+str(i%2))/m/(k+'.gz'))['result']['world']
        a=world('Plan');y=world('KB')
        if a['tape']==y['tape']:continue
        for l,v in zip(a['search_log'],y['search_log']):
            assert l['step']==v['step']
            f,t=l['f6'],v['f6']
            if f['commit']==t['commit']:continue
            step=l['step'];assert a['tape'][:step]==y['tape'][:step]and f['offer']['words']==t['offer']['words']
            words=[f['commit'],t['commit']];key=k+'_'+str(step)
            seq.append((r,a['tape'][:step],words,key))
            info.append((i,k,key))
            witness.append(dict(id=k,root=key,step=step,Plan=f,KB=t))
            break
        else:raise AssertionError(k)
    more=[]
    for t in read(H/'fixedunion.gz')['info']:
        u=t['picks']
        if u['KA']==u['KB']:continue
        x=read(W/'fixed'/(t['root']+'.gz'))
        more.append([x['r'],x['t']['prefix'],[x['t']['words'][u[a]]for a in ('KA','KB')],t['root']])
    store(W/'diff_selection.gz',dict(seq=seq,info=info,witness=witness,more=more))
    pin('DIAG',dict(fights=len(seq),fixed=len(more),objective='Exploratory all first divergences KB vs Plan, same public root and menu 8 additional Plan futures. 64 new futures on all KB-KA fixed changes. No reselection, no pooling with main. Offsets 7 and 8.'),[W/'diff_selection.gz',E/'decision11.py',D/'PICKS.json'])
    print(len(seq),len(more))
def run(part,parts):
    verify('DIAG')
    x=read(W/'diff_selection.gz')
    producer.produce('swing',x['seq'],8,7,int(part),int(parts))
    if int(part)<len(x['more']):producer.produce('extra64',x['more'],64,8,int(part),int(parts))
def report():
    verify('DIAG');guard();h.setup();idx=read(W/'diff_selection.gz')
    with closing(h.port.Paired())as obs:
        for tag,sub in [('swing','seq'),('extra64','more')]:
            result=[];samples=[];events=[]
            for i,(r,p,words,key)in enumerate(idx[sub]):
                j=len(p);k=r['id'];d=read(W/tag/(key+'.gz'))
                b=entry(r);y=defaultdict(list);names={};proof=[]
                for row in d['rows']:
                    a=row['a'];t=row['tape']
                    assert t[:j+len(words[a])]==p+words[a]
                    frames=paired(obs,b,t,j,row['key'])
                    assert frames[-1]['settled']==row['hp']
                    name=describe(frames,j,words[a]);names.setdefault(a,name);assert name==names[a]
                    paid=[sum(max(0,x-y)for x,y in f['paid'])for f in frames[j+1:]]
                    y[a].append((row['hp'],sum(paid[:len(words[a])]),sum(paid),row['key']))
                    if row['u']==0:proof.append([a,frames[j:]])
                    samples.append(dict(root=key,a=a,u=row['u'],hp=row['hp'],paid=sum(paid),early=sum(paid[:len(words[a])]),seconds=row['s'],proof=sig(frames)))
                assert [u[3]for u in y[0]]==[u[3]for u in y[1]]and len(y[0])==(8 if tag=='swing'else 64)
                delta=[v[0]-u[0]for u,v in zip(y[0],y[1])]
                avg=lambda a,n:st.fmean(o[n]for o in y[a])
                row=dict(id=k,root=key,donor=r['donor'],cell=r['cell'],step=j,old=names[0],new=names[1],oldHP=avg(0,0),newHP=avg(1,0),
                     earlyOld=avg(0,1),earlyNew=avg(1,1),paidOld=avg(0,2),paidNew=avg(1,2),
                     gain=st.fmean(delta),se=st.stdev(delta)/math.sqrt(len(delta)))
                if tag=='swing':
                    n=idx['info'][i][0];cold=read(W/f'cold{n%2}'/(k+'.gz'))
                    x=idx['witness'][i];ids=[x[a]['pick']for a in ('Plan','KB')]
                    for a,m in enumerate(('Plan','KB')):
                        role=next(z for z in cold['rows'] if z['mode']==m)
                        native=cold['witness'][role['shared']]
                        assert trace(native,r,j,words[a])==names[a]
                        row[m]=role['hp'];f=x[m]['result7']
                        row[m+'Rule']=f['reason'];row[m+'Focus']=str(f.get('focus'))
                        for suffix,v in [('C',f['steps'][0]['values']),('Pool',f.get('prior',[None]*16)),('Final',f['values'])]:
                            left,right=[v[h]for h in ids]
                            row[m+suffix]=None if left is None or right is None else right-left
                    row['actual']=row['KB']-row['Plan']
                result.append(row);store(W/'diagnose'/tag/(key+'.gz'),proof)
            table(tag.upper(),result);table(tag.upper()+'_TRIALS',samples)
            print(tag,len(result),round(sum(a['seconds']for a in samples),3),round(st.fmean(a['gain']for a in result),3))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
