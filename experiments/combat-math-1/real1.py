"""Development transfer and witnessed old-contract tests. Every attempt accounted for."""
from wide1 import *
from panel1 import attach
import inspect
class Bound:
    def __init__(self,guard):
        self.guard=guard;self.lab=Probe('g3');self.p=self.lab.p
    def bind(self,x):
        self.row=x['r'];self.req=x['request']
    def __call__(self,**kw):
        if 'seed'in kw:
            self.guard(self.row)
            assert kw['seed']==self.req['seed'] and kw['prefix']==self.req['prefix'] and kw['init']
        return self.lab(**kw)
    def close(self):self.lab.close()
class Auto(Wide):
    def __init__(self):
        super().__init__('w8')
        self.more=Wide('w4')
    def solve(self,*args,**kw):
        q=super().solve(*args,**kw)
        if q.get('stop')=='width':return dict(self.more.solve(*args,**kw),wide=True)
        return q
    def close(self):
        self.more.close();super().close()
def bill(lab,m):
    return [time.perf_counter_ns(),meter()[0],meter(m.p)[0],meter(m.more.p)[0]if isinstance(m,Auto)else 0,meter(lab.p)[0]]
def course(lab,m,inp,policy,game):
    t=bill(lab,m)
    row=walk(lab,m,inp,policy,game)
    u=bill(lab,m)
    verify=lab(**inp,actions=row['tape'])
    check.history(verify[0],inp)
    assert [q['index']for q in verify[1:]]==row['tape']
    assert [x['paid']for x in row['states']]==[q['paid']for q in verify[1:]]
    assert 'board'not in verify[-1]and sha(raw(verify[-1]))==row['terminal']
    assert [x['public']for x in row['states']]==[sha(raw(q))for q in verify[:-1]]
    return dict(row=row,start=t,end=u,wall=u[0]-t[0],cpu=sum(u[1:4])-sum(t[1:4]),peak=meter(m.p)[1])
def planned(tag,part):
    return read(M/f'{tag}/{part}.gz')
def reg():
    table=read(DOC/'EXPAND-LOCK.json')['development']
    table={k:v[0]for k,v in table.items()}
    for r in read(J/'coverage/portfolio.json'):table[str(r['rank'])]=r['agent']
    assert len(table)==109 and sum(x!='none'for x in table.values())==66
    return table
def cases(tag,part,scope):
    table=planned(tag,part)
    by={r['entry']:r for r in table}
    if scope=='dev':keys=[r['entry']for r in table if r['new']['admit']and 'Sown'in r['components']]
    elif scope=='smoke':keys=[e for e in sample(part,128)if by[e]['new']['admit']][:3]
    elif scope=='history':keys=[r['entry']for r in table if reg().get(r['rank'],'none')!='none']
    elif scope=='recheck':
        keys=[r['meta']['entry']for r in results(tag,part,'history')if r['fail']]
    elif scope=='main':
        f=frozen()
        keys=read(M/'samples.json')[part]
        assert hashfile(M/'samples.json')==f['real_sampling_plan']['hash']
    else:raise ValueError(scope)
    return [by[k]for k in keys]
def inputs(part,ranks):
    keys=set(ranks)
    data={x['r']['rank']:x for x in frames(part) if x['r']['rank']in keys}
    assert set(data)==keys
    return data
def old_contract(row,x,p,m):
    k=row['rank'];agent=reg()[k];group=read_split[row['world_key']]
    assert agent==row['old']['agent']
    inp=x['request'];v=read(port.record(int(k),group,agent))
    special=agent in ('blade','defer')
    oldrow=v['first']['row']if special else v['course']
    tape=[y['tap']for y in oldrow['events']]if agent=='blade'else oldrow['tape']
    # Original physical receipt can be reconstructed with an independent lab.
    seq=p(**inp,actions=tape)
    assert [f['index']for f in seq[1:]]==tape and sha(raw(seq[-1]))==oldrow['terminal']
    loss=sum(max(0,a-b)for f in seq[1:]for a,b in f['paid'])
    assert loss==oldrow['paid'if agent=='blade'else'loss'] and not 'board'in seq[-1]
    result=dict(old=agent,history=sha(raw(seq)),loss=loss,tape=tape)
    if not special:
        out=course(p,m,inp,port.wider,Game)
        record=out['row']
        assert [(y['price'],y['weight'],y['den'])for y in record['states']]==[(y['price'],y['weight'],y['den'])for y in oldrow['states']]
        result.update(actual=out)
    elif agent=='defer':
        record=port.dg.pilot(p,m,inp)
        result.update(actual=record)
    else:
        # Only the decision closure, never the parent's publication or initialization code.
        fn=inspect.getsource(port.bg.free_play)
        body=fn[fn.index('    def once()'):fn.index('    rec=dict(')]
        import textwrap
        env=dict(vars(port.bg),Probe=lambda tag:p,Machine=lambda tag:m,ver='wg',inp=inp,
                 handoff2=port.bg.optionalized()['handoff'])
        exec(textwrap.dedent(body).replace('finally:m.close();lab.close()','finally:pass'),env)
        record=env['once']()['row']
        result.update(actual=record)
    assert (record['paid'if agent=='blade'else'loss']==loss)
    assert (result['tape']==([y['tap']for y in record['events']]if agent=='blade'else record['tape']))
    result['passed']=True
    return result
def actual(tag,part,scope,j,n):
    where=M/tag/f'{part}-{scope}'
    if scope=='main':assert pinned(frozen())
    todo=cases(tag,part,scope)[j::n]
    _,_,guard=authorized(part)
    opened=inputs(part,[r['rank'] for r in todo if scope in ('history','recheck')or r['new']['admit']or r['old']['admit']])
    p=Bound(guard);outputs=[]
    for row in todo:
        safe1()
        k=row['rank'];rec=dict(meta=row,ok={},fail={});outputs.append(rec)
        if k not in opened:continue
        x=opened[k];guard(x['r']);p.bind(x)
        for version in (['history']if scope in ('history','recheck')else ['old','new']if int(k)%2 else ['new','old']):
            if version!='history'and not row[version]['admit']:continue
            m=None;t=time.monotonic();start=None
            try:
                if version=='history':
                    m=Wide('wg' if reg()[k]=='blade'else'w4')
                    rec['ok'][version]=old_contract(row,x,p,m)
                elif version=='old':
                    if row['old']['agent']not in ('fixed','finite'):
                        rec['fail'][version]='special, separate regression';continue
                    m=math5.Machine('m40b')
                    start=bill(p,m)
                    rec['ok'][version]=course(p,m,x['request'],port.wider,math5.Game)
                else:
                    m=Auto()
                    start=bill(p,m)
                    rec['ok'][version]=course(p,m,x['request'],send,Game)
            except Exception:
                rec['fail'][version]=traceback.format_exc()[-1400:]
                if start and m.p.poll() is None:
                    rec.setdefault('aborted',{})[version]=[start,bill(p,m)]
                print('failure',k,version,rec['fail'][version][-340:],flush=True)
            finally:
                if m:
                    try:m.close()
                    except AssertionError:rec['fail'][version]=rec['fail'].get(version,'')+' | service stopped'
                rec.setdefault('wall_s',{})[version]=time.monotonic()-t
        if len(outputs)%10==0:print(scope,j,len(outputs),now(),flush=True)
    p.close()
    put1(where/f'{j}.gz',outputs)
def results(tag,part,scope):
    base=M/tag/f'{part}-{scope}'
    d=read(base/'done.json')
    out=[]
    for j,h in enumerate(d['shards']):
        f=base/f'{j}.gz';assert hashfile(f)==h
        out.extend(read(f))
    assert Counter(r['meta']['entry']for r in out)==Counter(r['entry']for r in cases(tag,part,scope))
    return out
def run(tag,part,scope,n):
    sec=groupwork(__file__,[(tag,part,scope,j,n)for j in range(n)])
    base=M/tag/f'{part}-{scope}'
    put1(base/'done.json',dict(shards=[hashfile(base/f'{j}.gz')for j in range(n)],seconds=sec,source=newpieces(),at=now()))
    out=results(tag,part,scope)
    print(part,scope,len(out),Counter(k for r in out for k in r['ok']),Counter(k for r in out for k in r['fail']),sec)
if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==4:run(*args[:3],int(args[3]))
    else:actual(*args[:3],*map(int,args[3:]))
