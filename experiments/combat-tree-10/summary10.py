"""Work in progress diagnostics. Development worlds only."""
from local10 import *
def matrix(label):
    data=[]
    for f in (OUT/'dev'/label).glob('*.gz'):
        rec=read(f);x=rec['result']
        sc=get('scout/'+f.name)
        c=Counter()
        for j,turn,n,k,t in x.get('log',[]):
            c['root']+=1
            if 'grid' in t:
                c['probe']+=1;c['steps']+=t['steps'];c['clipped']+=t['clipped']
                if t['best']:
                    c['swaps']+=1
                    c['uncommitted']+=t['agreed'] is None
                    c['extra']+=t['options'][t['best']][2]<0
            else:
                c[t.get('skip','off')]+=1
                if t.get('base')!=t.get('path'):c['moveWin']+=1
        data.append((f.stem,sc['cell'],sc['enc'],x['settled']-sc['settled'],int(x['won'])-int(sc['won']),x['whole']/1e6,c,x['backend']))
    return data
def report(label):
    data=matrix(label)
    if not data:return
    for cell in CELLS+['all']:
        rows=[x for x in data if x[1]==cell or cell=='all']
        if not rows:continue
        hp=[x[3]for x in rows];win=[x[4]for x in rows]
        c=sum([x[6]for x in rows],Counter())
        print(cell,len(rows),round(mean(hp),2),sum(win),win.count(1),win.count(-1),sum(h>0 for h in hp),sum(h<0 for h in hp),round(mean(x[5]for x in rows)),c['swaps'])
    print(c)
    print('flips',[(s,e,d)for s,_,e,d,w,*rest in data if w])
if __name__=='__main__':report(sys.argv[1])
