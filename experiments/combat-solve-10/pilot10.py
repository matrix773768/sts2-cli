from methods10 import *
def pilot(tag,arms,ids):
    plan=roots('plan')
    which=plan['closed']+plan['open'] if ids=='all' else ids.split(',')
    store(tag+'/lock.json',dict(binary=hashfile(EXE),network=hashfile(DOC/'WEIGHTS.txt'),
                 cfg={v:METHODS[v]for v in arms},ids=which))
    with engine()as h:
        for k in which:
            if (OUT/tag/(k+'.gz')).exists():continue
            g,s=root(k)
            scores={a:query(h,g,s,METHODS[a])for a in arms}
            if 'D' in arms and 'K' in arms:
                assert scores['D']['pool']==scores['K']['pool'] and scores['D']['signals']==scores['K']['signals']
            if 'C' in arms and 'B' in arms:
                v,w=scores['B'],scores['C']
                assert v['pool'][:v['initial']]==w['pool'][:w['initial']]and v['signals']==w['signals']
            store(tag+'/'+k+'.gz',scores)
            print(k,[(a,round(q['ns']/1e6,1),q['initial'],q['added'],q['fresh'],q['winner'],q['cuts'])for a,q in scores.items()])
if __name__=='__main__':pilot(*sys.argv[1:])
