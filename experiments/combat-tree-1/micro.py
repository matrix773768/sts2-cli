from menus import *
def micro():
    groups=defaultdict(list);averages=[]
    (OUT/'micro').mkdir(exist_ok=True)
    with service('paired') as h:
        for r in roster():
            k=r['rank'];f=f'micro/{k}.gz'
            if not (OUT/f).exists():
                z=command(h,r,'W0',number('complete-outer',r['key'],0))
                equal(z,group(r,0)['W0'],'W0',False)
                save(f,z)
            z=get(f)
            rows=[v for v in get(f'menus/{k}-W0.gz')['K'] if v[0]==3]
            assert z['I']==[[len(rows),len(rows[3::8])]]
            for row,v in zip(rows[3::8],z.get('V',[]),strict=True):
                assert row[1]==v[0] and row[3]==v[1] and row[10:12]==v[5:7] and row[5:7]==v[8:10]
                for sub in ['all','slow' if v[1] else 'simple']:
                    groups[r['room'],sub].append(v)
    for (room,sub),values in groups.items():
        for i,a in enumerate(['cheap10','status','shared_status','inventory','shared_inventory']):
            offset=4+3*i
            averages.append(dict(room=room,part=sub,mode=a,n=len(values),usec=mean(v[offset] for v in values)/1000,
                median_us=median(v[offset] for v in values)/1000,nodes=mean(v[offset+1] for v in values),
                edges=mean(v[offset+2] for v in values),kept=mean(v[3] for v in values) if i>2 else 1))
    table('MICRO.csv',averages)
    print([(q['mode'],q['n'],round(q['usec'],2)) for q in averages if q['part']=='all'])
if __name__=='__main__':micro()
