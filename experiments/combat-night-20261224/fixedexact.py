"""Consume the same compressed FULL ledgers as panelcheck after qualification.
Compare every matched deterministic search ledger, C option and price receipt,
with byte-identical raw candidate subobjects, including timing-free inner quotations."""
from nbase import *
from concurrent.futures import ProcessPoolExecutor
from compactread import lazy
from fullparity import clean
def select(file,wanted):
    block=lazy(file)['items']
    for x,y in block.ranges:
        data=block.data
        j=data.index(b',"ticket":',x,y)
        row=orjson.loads(memoryview(data)[x+8:j])
        if row['key']in wanted:
            record=orjson.loads(memoryview(data)[x:y])
            assert record['info']==row and set(record)=={'info','ticket'}
            yield row,record['ticket']
            del record
def attest(x):
    w=x['world'];p=x['proof'];r=x['result']
    assert x['verified']and x['verification']=='FULL'
    stripped=[]
    for log in w['search_log']:
        node=clean({k:v for k,v in log.items()if k not in ['options','prefixes','scores']})
        node.update({k:log[k]for k in ['options','prefixes','scores']if k in log})
        stripped.append(node)
    return dict(world=sig([w[k]for k in ('world','tape','settled','ov_end','ov_fights','act2_milestones','hash','audit_root_public','cards')]),
       lanes=sig(clean([r['c_receipts'],r['b_receipts'],w['por']['additional']])),
       calls=sig([w['por']['cHead'],x['lanes']]),policy=sig(stripped),
       strict=sig([p[k]for k in ('trace','settlement','boundary','counts')]))
def group(job):
    m,lookup=job
    found=[];receipts={}
    for tag,rows in lookup.items():
        f=T/'fixed'/tag/'receipts'/m[:2]/(m+'.gz')
        dig=fh(f);count=0
        for item,ticket in select(f,rows):
            i=item['rank'];arm=item['arm'];count+=1
            assert (dig,i,arm)==rows[item['key']]
            x=attest(ticket)
            if i in receipts:
                assert receipts[i]==x,(m,i,arm,[k for k in x if receipts[i][k]!=x[k]])
                found.append([i,x])
            else:receipts[i]=x
            del ticket
        assert count==len(rows)
    assert len(found)==len(receipts)
    return found
def run(tag,ref,candidate,n='4',prior='-'):
    p=T/'fixed'/tag;doc=read(p/'verified.json');assert doc['results']==fh(p/'matrix.gz') and not doc['unresolved']
    assert read(p/'paired/independent.json')['inputs']==fh(p/'paired/main.json')
    cfg=read(p/'spec.json')
    pairs=defaultdict(dict)
    for u in read(p/'matrix.gz'):
        if u['arm']in (ref,candidate):
            assert u['full'];pairs[u['rank']][u['arm']]=u
    previous={};pre=None
    title=f'ordered-{ref}-{candidate}.gz'
    if prior!='-':
        a=T/'fixed'/prior;z=read(a/title);pre=fh(a/title)
        assert z['proof']==fh(a/'matrix.gz')and z['names']==[ref,candidate]
        previous={i:(x,keys)for i,x,keys in z['rows']}
    lookup=defaultdict(lambda:defaultdict(dict));keys={};totals=Counter();meter=defaultdict(Counter)
    for i,pair in sorted(pairs.items()):
        x=pair[ref];y=pair[candidate]
        for k in ('seed','master','j','cell','enc','entry','loss','end','drink','win','steps','crows','ccalls','decisions','actions','b','c','d','tape','trace','boundary','invalid'):
            assert x[k]==y[k],(i,k)
        totals.update({k:x[k]for k in ('steps','crows','ccalls','decisions','actions','b','c','d')})
        label='same'if x['origin_run']==y['origin_run']else 'mixed'
        meter[label].update(n=1,ref=x['cost'],arm=y['cost'],base=x['cpu'],other=y['cpu'])
        keys[i]=[[a[k]for k in ('key','file','origin_run')]for a in (x,y)]
        if i in previous:
            assert previous[i][1]==keys[i];continue
        for elt in (x,y):
            lookup[elt['master']][elt['origin_run']][elt['key']]=(elt['file'],i,elt['arm'])
    assert len(pairs)==doc['entries']and len(pairs)*len(cfg['arms'])==doc['attempts']
    found=dict((i,x)for i,(x,_)in previous.items())
    guard(1e9)
    with ProcessPoolExecutor(int(n))as ex:
        for j,g in enumerate(ex.map(group,[(m,dict(z))for m,z in lookup.items()],chunksize=2)):
            for i,x in g:assert i not in found;found[i]=x
            if j%256==0:print(now(),tag,j,len(found),len(lookup),round(guard()['ram']/1e9,1),flush=True)
    assert set(found)==set(pairs)
    report=dict(proof=doc['results'],names=[ref,candidate],reader=fh(Path(__file__)),excludes='clock fields and nplan telemetry only',
        reused=len(previous),prior=pre,counts=totals,billing=meter,rows=[[i,found[i],keys[i]]for i in sorted(found)])
    print(put(p/title,report),tag,len(found),totals,meter,flush=True)
if __name__=='__main__':run(*sys.argv[1:])
