"""Measure small root laws independently of H. No M intervention in live play."""
from gridss import *
from buildss import build,source,once
def instrument():
    v=source();x=v['math12.rs']
    x=once(x,'    self.branch2();\n    let pre=self.nodes[0].win;',
        '    self.branch2();\n    self.audit_m_ss();\n    let pre=self.nodes[0].win;')
    v['math12.rs']=once(x,'pub(super) fn execute(){',(HOME/'mgrid.rs').read_text('utf8')+'\npub(super) fn execute(){')
    return v
def collect(tag,series,group,n,lane,total):
    check()
    batch=[r for r in positions(group)if r['arm']=='M']
    if int(n):batch=batch[:int(n)]
    file=OUT/'mtrace'/f'{time.time_ns()}-{os.getpid()}.jsonl'
    file.parent.mkdir(exist_ok=True)
    count=Counter();offset=0
    with setting(D2=0,D2_K=4,D2_FUEL=100,D2_PRICE=0,D2_TRACE=0,D2_OUT='',SS1_FILE=str(file)),closing(Client(tag))as host:
        for i,r in enumerate(batch):
            if i%int(total)!=int(lane):continue
            k=f'grid/{series}/'+r['key']+'.gz'
            if (OUT/k).exists():continue
            a=host.replay(r['wire'],r['idx'])
            with file.open('rb')as fp:
                fp.seek(offset);d=orjson.loads(fp.readline());assert not fp.read()
                offset=fp.tell()
            base=get('base/'+r['id']+'.gz')['result']['math']['quotes'][r['idx']]
            for u in ('j','path','word','quote','fee','nodes','work'):
                assert orjson.loads(orjson.dumps(a[u]))==base[u],(r['key'],u)
            if d['holes']:
                d['unresolved']=d['arms'];d['arms']=[]
                count['unresolved']+=1
            if d['arms']:count['finite'if d['finite']else'unlimited']+=1
            count['n']+=1;count['rows']+=sum(len(b['rows'])for b in d['arms'])
            save(k,orjson.dumps(dict(r={k:v for k,v in r.items() if k!='wire'},tag=tag,data=d,group=group)))
            if count['n'] in (1,5)or count['n']%30==0:info(lane,count)
    info(lane,count)
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='make':build(a[0],instrument())
    elif cmd=='run':lanes(int(a[-1]),'collect',*a[:-1])
    elif cmd=='collect':collect(*a)
    else:raise ValueError(cmd)
