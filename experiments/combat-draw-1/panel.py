"""Whole-world split within TREE-8 two-act DEV, before any optimization."""
from lab import *
from plan8 import cohort,sample
import register8
import lab9
from ctypes import c_uint64,byref,windll,c_void_p
def schedule():
    verify()
    assert old.get('registry.json')['use'].startswith('dev unrestricted research')
    roster=old.get('registry.json')['worlds']
    pop=cohort('dev',192)
    roles={};seen=set()
    for role,n in [('pilot',4),('confirm',6)]:
        rows=[]
        for cell in sorted(CELLS,key=lambda c:len(set(p[0]for p in pop[c]))):
            count=0
            for i,j in pop[cell]:
                world=roster['dev'][i];aliases=register8.ids.four(world)
                if aliases&seen:continue
                assert len(aliases)==4
                seen.update(aliases)
                v=old.get(f'p2/dev/{i:04}.gz')
                assert v['verified'] in ('FULL','FULL-prefix') and v['master']==world['master']
                req,e=sample('dev',i,j);assert req['seed']==world['seed']
                rows.append(dict(group=role,cell=cell,num=count,id=role[0]+cell+'-'+str(count),
                  donor=sha(raw(world))[:16],i=i,j=j,prefix=sha(raw(req)),
                  receipt=digest(old.OUT/f'p2/dev/{i:04}.gz')))
                count+=1
                if count==n:break
            assert count==n
        roles[role]=sorted(rows,key=lambda r:(r['num'],CELLS.index(r['cell'])))
    assert len(seen)==320
    for role in roster:
        if role!='dev':assert not any(register8.ids.four(w)&seen for w in roster[role])
    info('DEV',save('sample.json',dict(roles=roles,source=DEV,selector=digest(__file__),
       schedule='person-disjoint across eight cells and both arms of the split. Each opening + first new decision on turn >=2 under archived a4, no replacement. Only held DEV after freeze.',aliases=len(seen),
       tie='first by original 1e-9, require identical choice and menus for lossless, max abs FP error 1e-8, probability mass 1e-10, never discard tail')))
def panel(group):
    assert group=='pilot' or (group=='confirm'and (OUT/'freeze.json').exists())
    return get('sample.json')['roles'][group]
def request(row):
    assert digest(old.OUT/f"p2/dev/{row['i']:04}.gz")==row['receipt']
    q,e=sample('dev',row['i'],row['j'])
    assert sha(raw(q))==row['prefix']
    return q
class Host(lab9.Tree):
    def __init__(self,tag):
        self.tag=tag
        if tag=='a4':self.exe=build9.binary(tag)
        else:
            self.exe=OUT/f'bin/{tag}/tree9.exe'
            assert digest(self.exe)==get(f'bin/{tag}/pin.json')['exe']
        self.log=OUT/'stderr'/f'{time.time_ns()}.log'
        self.log.parent.mkdir(exist_ok=True)
        envp=dict(os.environ,TREE9_MODEL=str(build9.network()),RUST_BACKTRACE='1')
        with self.log.open('xb') as fp:self.p=subprocess.Popen([self.exe],stdin=-1,stdout=-1,stderr=fp,env=envp)
    ask=types.FunctionType(lab9.Tree.ask.__code__,dict(vars(lab9),guard=guard))
    def cpu(self):
        c=[c_uint64()for _ in range(4)]
        assert windll.kernel32.GetProcessTimes(c_void_p(self.p._handle),*[byref(t)for t in c])
        return 100*(c[2].value+c[3].value)
def roots(group):
    for r in panel(group):
        a=get(f"base/{r['id']}.gz")
        for title,j in a['points'].items():
            q=request(r);q['prefix']+=a['fight']['tape'][:j]
            yield dict(r,stage=title,key=r['id']+'-'+title,at=j),q
def baseline(group):
    verify()
    info('archive a4',nine.get('a4/freeze.json')['arms']['E'])
    with closing(Host('a4'))as host:
        allrows=[]
        for r in panel(group):
            f=f"base/{r['id']}.gz"
            if (OUT/f).exists():v=get(f)
            else:
                q=request(r);c=host.cpu()
                v=host.ask(**q)
                assert 'gap' not in v,v.get('gap')
                pick={'open':0}
                m=next((i for i,z in enumerate(v['rows'])if z['s'] and z['t']>=2),None)
                if m is not None:pick['mid']=m
                v=dict(fight=v,points=pick,cpu=host.cpu()-c)
                save(f,orjson.dumps(v))
            g=v['fight'];s=g['rows'][0]['s']
            allrows.append(dict(group=group,id=r['id'],cell=r['cell'],donor=r['donor'],enc=g['entry']['enc'][0],
              hp=g['hp'],won=int(g['won']),actions=len(g['tape']),mid=v['points'].get('mid',''),ms=round(g['wall']/1e6,3),
              first_cross=s['mass'][0][7],first_rep=s['mass'][0][10],receipt=digest(OUT/f)))
    export(group.upper()+'_BASE.csv',allrows)
    info(group,len(allrows),Counter(r['cell']for r in allrows if r['mid']==''),mean(r['first_cross']for r in allrows))
if __name__=='__main__':
    if sys.argv[1]=='plan':schedule()
    else:baseline(sys.argv[1])
