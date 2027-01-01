"""Read small native results, never handed to controllers."""
from hub7 import *
def where(label,mode,id):return W/label/mode/(id+'.gz')
def observation(z):
    r=z['case'];m=z['mode']
    x=z.get('result');w=x and x['world']
    control=z.get('control')
    key=['hp','win','time','moves','cost']
    if control:
        hp=control['settled'];win=control['won'];ns=control['whole']
        tape=control['tape']
    else:
        a=w['settled'][0];hp=a['hp'];win=a['win'];ns=round(x['wall']*1e9)
        tape=w['tape']
    assert bool(win)==(hp>0)
    extra=Counter()
    if w:
        for l in w['search_log']:
            v=l.get('f6',{})
            extra.update(roots=1,walk=l['stats']['steps'],old=l['count'],picks=int(bool(v.get('pick'))))
            if not v.get('offer'):continue
            extra.update(options=v['offers'],menus=1,multi=int(v['offers']>1),menu_ns=v['menu_ns'])
            for b in v.get('network7',[]):
                extra.update(worlds=b[0][0],trials=b[0][1],init_ns=b[0][2],copy_ns=b[0][3],native_ns=b[0][4],ipc_ns=b[1])
            if 'network7'not in v:extra.update(native_ns=v.get('sample_ns',0),ipc_ns=v.get('price_ns',0))
            a=v.get('result7')
            if a:
                extra.update(deeper=int(len(a['steps'])>1),switch=int(a.get('initial',a['pick'])!=a['pick']))
                for j in a['steps']:
                    refs=j.get('source',[])
                    extra.update(traversed=j['n'],leaves=j['cCount'],reuse=sum(x[0]=='C'for x in refs),
                        quotes=len({x[1]for x in refs if x[0]=='new'})if refs else j['cCount'],
                        timeout=sum('error'in x for c in j['evidence']for x in c))
    return dict(id=r['id'],donor=r['donor'],cell=r['cell'],hard=int(r['cell'][1:]in ('Elite','Boss')),
        mode=m,hp=hp,win=int(win),ns=ns,tape=sig(tape),moves=len(tape),**extra)
def getrows(label,arms,group,base=None):
    batch=panel(group)
    matrix=defaultdict(list)
    for r,b in batch:
        id=r['id']
        entries={}
        for m in arms:
            f=where(base if base and m in ('T','P','N')else label,m,id)
            if not f.exists():break
            try:
                z=get(f)
                assert z['case']==r and z['b']==b and z['mode']==m
            except EOFError:break
            entries[m]=observation(z)
        if len(entries)==len(arms):
            for m in arms:matrix[m].append(entries[m])
    return matrix
def weights(batch,metric):
    groups=defaultdict(list)
    for x in batch:
        if x['hard']:groups[x['cell']].append(x[metric])
    return st.fmean(st.fmean(c)for c in groups.values())if groups else 0.
def summary(table,anchor,detail=False):
    first=table[anchor]
    for arm,c in table.items():
        s=Counter()
        for x in c:s.update({k:v for k,v in x.items()if type(v)is int})
        assert all(x['id']==y['id']for x,y in zip(c,first))
        res=[(x['id'],x['hp']-y['hp'])for x,y in zip(c,first)if x['hp']!=y['hp']]
        print(arm,len(c),s['hp'],s['win'],round(s['ns']/1e9,2),'d',sum(v for _,v in res),len(res),
            'hard',round(weights(c,'hp')-weights(first,'hp'),3),round(weights(c,'win')-weights(first,'win'),4),
            'changed',sum(x['tape']!=y['tape']for x,y in zip(c,first)),'edit',s['picks'],s['switch'],'extra',round((s['native_ns']+s['ipc_ns'])*1e-9,2),'cap',s['timeout'])
        if detail:print(sorted(res,key=lambda x:-abs(x[1]))[:15])
def report(label,arms,group,base='',detail=''):
    matrix=getrows(label,arms.split(','),group,base)
    summary(matrix,arms.split(',')[0],detail)
if __name__=='__main__':report(*sys.argv[1:])
