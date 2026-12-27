"""Replay failed native prefixes, identify first mismatch. Only non-reserved DEV."""
from roll8 import *
from walk8 import panel
def booked(label):
    if label.startswith('pair-'):
        group=label[5:];schedule=read(Z/f'schedule/{group}.json')
        for j,row in enumerate(schedule['rows']):
            v=read(Z/f'paired/{group}/{j}.gz')
            assert v['key']==row['key']
            for arm,t in v['results'].items():
                if t.get('error'):yield row['rank'],v['key'],arm,t
    else:
        src=Z/'scout'/label
        for part in sorted(src.glob('part-*.gz')):
            for v in read(part):
                t=v['record']
                if t.get('error'):yield v['rank'],v['key'],t.get('arm','X'),t
def show(f):
    if not 'board'in f:return dict(end=f.get('settled'))
    b=f['board']
    return dict(turn=b['turn'],hp=b['hp'],energy=b['energy'],powers=b['powers'],block=b['block'],
        draw=sum(n for _,n in b['bag']),foes=[(x['hp'],x['block'],x['powers'])for x in b['enemies']],
        hand=[(c['kind'],c['level'],c['cost'])for c in b['hand']],discard=len(b['discard']))
def replay(x,t,live,cold,u,mode):
    f=open_live(live,x['request'])
    g=Game8(f);s=g.init;out=[];nf=None
    try:
        steps=cold(**x['request'],actions=t['tape'])
        check.history(steps[0],x['request']);assert steps[0]==x['f']
        for j,a in enumerate(t['codes']):
            i=t['tape'][j]
            assert compare8(g,s,u,f)[a]==i and t['moves'][j]==f['detail'][i]
            nf,=live(actions=[i])
            assert {k:v for k,v in nf.items()if k not in ('pet','history','revivals')}==steps[j+1]
            b=f['board'];y,paid,w,d=edge8(g,s,a,u,b['hp'],nf)
            rec=dict(code=a,idx=i,turn=b['turn'],paid=paid,mass=[str(w),str(d)],state=sha(raw(list(map(str,s)))),event=f['detail'][i],next=sha(raw(nf)))
            if a and rec['event'].startswith('PlayCard'):
                rec.update(name=b['hand'][int(re.search(r'\d+',rec['event']).group())]['kind'],strike=g.strikes-s[354]+s[170])
            out.append(rec);f,s=nf,y
        if mode=='follow'and s is not None:
            compare8(g,s,u,f);quote(g,s,u,t['arm'],0)
        return dict(status='matched',trace=out,last=show(f))
    except Exception:
        error=traceback.format_exc()
        parts=[]
        if u.p.poll()is None and s is not None and nf is not None and 'DrinkPotion'not in f['detail'][i]:
            try:
                cost,draw,turn,d,opts=u.step(g,s,a)
                parts=[dict(cost=cost,draw=draw,turn=turn,d=str(d),size=len(opts))]
                parts.extend((str(n),list(map(str,k)))for n,k in opts[:3])
            except Exception:pass
        return dict(status='unresolved',trace=out,before=show(f),after=show(nf)if nf else None,s=list(map(str,s))if s else None,
                    f=f,nf=nf,failed=t['moves'][len(out):len(out)+1],error=error[:1800]+error[-250:],parts=parts)
def run(tag,label,scan,bases,mode='prefix'):
    bind8();pool={r['rank']:r for r,*_ in panel(scan)}
    entries=[(pool[k],a,t)for name in bases.split('+')for k,h,a,t in booked(name)if key(pool[k])==h]
    sub=list({r['rank']:r for r,a,t in entries}.values());data=actual(sub)
    live=Life();cold=Probe('g3');out=[]
    try:
        with worker8(tag)as u:
            for r,arm,t in entries:
                z=replay(data[r['entry']],t,live,cold,u,mode)
                out.append(dict(z,rank=r['rank'],key=key(r),arm=arm))
                print(r['rank'],arm,z['status'],len(z['trace']),z.get('failed',[]))
                if u.p.poll()is not None:u.__init__(tag)
    finally:live.close();cold.close()
    save('backtrack/'+label+'.gz',dict(tag=tag,scan=scan,bases=bases,mode=mode,rows=out))
if __name__=='__main__':run(*sys.argv[1:])
