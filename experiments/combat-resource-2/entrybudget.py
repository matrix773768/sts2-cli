from devbudget import *
def cards(seq):
    b=seq[0]['board']
    return sorted({x['kind']for x in b['hand']}|{x['kind']for x,n in b['bag']})
def census():
    data=[]
    with closing(Paired())as reader:
        for r in get('roles.json')['groups']['dev'].values():
            if r['cell']not in ['1Elite','2Elite','1Boss','2Boss','2Normal','2Weak']:continue
            file=f"pilot/b1/{r['id']}.gz"
            y=get(file)['runs']['panel']['result']if (OUT/file).exists()else{}
            z=reader(**req(r),init=True,actions=y.get('tape',[]))
            opts=cards(z)
            print(r['id'],','.join(x for x in opts if 'Strike'not in x or 'Pommel'in x),flush=True)
            data.append(dict(r=r,cards=opts,hand=[x['kind']for x in z[0]['board']['hand']]))
    save('visible.json',data)
if __name__=='__main__':census()
