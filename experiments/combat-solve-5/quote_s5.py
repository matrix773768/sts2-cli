from batch_s5 import *
def scan(tag,part):
    old=read(Z/'b0.gz');rows=parent()
    reserved={r['donor']for r in panel()if r['role']=='transfer'}
    current=tag!='b0'
    if current or part=='reserved':
        from fixed_s5 import locked5
        locked5('b1')
    else:assert read(Z/'preregister.json')['scope']['code']==hashfile(H/'open_s5.py')
    data=[];counts=Counter()
    u=None;t=time.perf_counter()
    try:
        for i,((r,f),v)in enumerate(zip(stream(),old,strict=True)):
            if part!='all'and (r['donor']in reserved)!=(part=='reserved'):continue
            if not u:
                if current:
                    from fixed_s5 import New
                    u=New(tag)
                else:u=Logged('candidate')
            if current:
                a,g=enter(f,u,tag)
                if a['static']:verify_menu(f,g,u,a)
            else:
                a=v;g=Extended(f)if not a['blocks']else None
            assert v['rank']==r['rank'] and v['key']==sha(raw([r['entry'],r['donor']]))
            item=dict(rank=r['rank'],key=v['key'])
            if current:item['domain']=a
            if not a['blocks']:
                assert a['menu']==sha(raw(sorted(check.compare(g,g.init,u,f).items())))
                try:
                    before=clock2(u);q,m=u.plan(g,g.init,1)
                    stats=cost2(before,clock2(u))
                    item.update(quote=q,events=u.events[-1],reps=len(m),cpu=stats['cpu'],wall=stats['wall'])
                    if 'path'not in q:item['failure']='no-terminal'
                    else:assert q['path']and q['path'][0]in check.menu(g,f)
                except Exception:
                    item['failure']=traceback.format_exc()[-850:]
                    print('failed',r['rank'],item['failure'][-160:])
                    if u.p.poll()is None:u.close()
                    u=None
                counts[(r['room'],r['stage']=='deny','failure'not in item)]+=1
            data.append(item)
            if len(data)%1024==0:print(i,round(time.perf_counter()-t,2),counts)
    finally:
        if u:u.close()
    save(f'quotes/{tag}-{part}.gz',data)
    print(len(data),counts,round(time.perf_counter()-t,2))
if __name__=='__main__':scan(*sys.argv[1:])
