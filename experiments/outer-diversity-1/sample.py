"""Read-only indexed sample and restore. Never advances a combat or uses later-stage selection filters."""
from current import *
import argparse,random
def select(arr,index,rules,opts):
    f=opts.floor
    if not (1<=f<=30 and ((opts.act==1)==(f<=16))):raise ValueError('floor/act mismatch')
    n=arr['n'][:,f];levels=arr['level'][:,f];smith=arr['smith'][:,f]
    mask=(n>0)&(n>=opts.size[0])&(n<=opts.size[1])&(levels>=opts.up[0])&(levels<=opts.up[1])
    mask&=(smith>=opts.smith[0])&(smith<=opts.smith[1])
    if opts.pool=='main':mask&=arr['main']>0
    if opts.arm:mask&=np.arange(len(n))%4==ARMS.index(opts.arm)
    if opts.group!=None:mask&=np.arange(len(n))//4==opts.group
    if opts.donor:
        z=np.uint64(int(opts.donor,16));assert z>0
        mask&=np.repeat((arr['origin'][:,1:f+1]==z).any(axis=1),4)
    hold=np.repeat(arr['quarantine'],4)
    if not opts.include_uncertain:mask&=(hold==0)|(hold>f)
    if opts.native:
        if f not in (15,30):raise ValueError('only pre-boss floors 15/30 have checked fixtures')
        mask&=arr['native'][:,int(f==30)]>0
    if opts.pair and opts.pair[0]==opts.pair[1]:raise ValueError('two different names required')
    if opts.card or opts.pair or opts.mechanism:
        first=arr['first'];names=index['names']
        def has(k):
            h=first[names.index(k)]
            return (h>0)&(h<=f)
        for k in opts.card+list(opts.pair or []):mask&=has(k)
        for tag in opts.mechanism:
            left,right=rules['combos'][tag]
            mask&=np.logical_or.reduce([has(x)&has(y) for x in left for y in right if x!=y])
    choices=list(map(int,np.flatnonzero(mask)))
    return len(choices),random.Random(opts.seed).sample(choices,min(opts.limit,len(choices)))
def restore(reader,group,role,floor,native=False,trace=False):
    events=group['events'];deck=reader.start.copy();gold=99;op=[];donors=set();steps=0
    p=group['proposals'][role];uid=group['group']
    for t,(offset,income,pause) in enumerate(events):
        m=reader.menu(offset);source,j,a,f,k,options,skip,part,ix=m
        if f>floor:break
        tx=p['ops'][t];choice,mask,before,debit,after,items=tx
        assert gold==before
        if k==2:
            valid=[j for j,x in enumerate(deck) if reader.cards[x]['up']!=None]
        else:valid=[j for j,(ids,c,on,_) in enumerate(options) if ids and on and c<=gold+income]
        assert mask==sum(1<<j for j in valid) and (choice in valid or (choice==-1 and skip))
        if choice==-1:assert debit==0 and not items
        elif k==2:
            assert items==[[choice+1,reader.cards[deck[choice]]['up']]] and debit==0
            deck[choice]=items[0][1]
        else:
            assert options[choice][1]==debit and [v[1] for v in items]==options[choice][0]
            for num,x in items:assert num==len(deck)+1;deck.append(x)
        gold+=income-debit;assert gold==after and gold>=0
        op.append(dict(floor=f,donor=source,source_step=j,part=part,row=ix,kind=k,options=options,
                       skip=skip,income=income,pause=pause,transaction=tx))
        donors.add(source);steps+=1
        if f==floor:break
    assert op[-1]['floor']==floor
    values=[reader.facts[x] for x in deck];canon=sig(sorted(values));ordered=sig(values)
    if floor in (15,16,30):
        s=next(s for s in p['snaps'] if s[1]==floor)
        assert [s[2],s[3],s[8],s[9],s[10]]==[steps-1,gold,deck,canon,ordered]
    state=dict(group=uid,arm=p['arm'],main=group['main']==p['arm'],synthetic=True,act=a,floor=f,
            boundary='after_operation',step=steps-1,donors=sorted(donors),gold=gold,deck=[[j+1,x,*reader.facts[x]] for j,x in enumerate(deck)],
            canonical=canon,ordered=ordered,actual_context=None,natural_reachability=None)
    if trace:state['prefix']=op
    if native:
        assert floor in (15,30)
        binary=open_pin(read(Z/'build/readback.json')['binary'])
        packet=subprocess.check_output([binary,'show'],input=packed([a,gold,deck])+b'\n')
        fixture=orjson.loads(packet)
        assert fixture['deck']==[[j+1,x] for j,x in enumerate(deck)] and fixture['gold']==gold and fixture['floor']==floor
        state['synthetic_fixture']=fixture
    return state
def parser():
    p=argparse.ArgumentParser()
    p.add_argument('--act',type=int,choices=[1,2],default=2)
    p.add_argument('--floor',type=int)
    p.add_argument('--pool',choices=['main','all'],default='main')
    p.add_argument('--group',type=int);p.add_argument('--arm',choices=ARMS)
    p.add_argument('--card',action='append',default=[]);p.add_argument('--pair',nargs=2)
    p.add_argument('--mechanism',action='append',default=[]);p.add_argument('--donor')
    for name in ('size','up','smith'):p.add_argument('--'+name,type=int,nargs=2,default=(0,255))
    p.add_argument('--limit',type=int,default=1);p.add_argument('--seed',type=int,default=26121853)
    for flag in ('native','trace','include-uncertain'):p.add_argument('--'+flag,action='store_true')
    return p
def main():
    if not __debug__:raise RuntimeError("assertions required")
    opts=parser().parse_args()
    if opts.floor==None:opts.floor=16 if opts.act==1 else 30
    assert opts.limit>=0
    if (L/'archive.json').exists():open_pin(read(L/'archive.json')['closed'])
    if (L/'manifest.json').exists():
        for ref in read(L/'manifest.json')['ledger'].values():open_pin(ref)
    index=read(Z/'index.json');data=load(index['groups']);bank=Independent();meta=read(Z/'bank.json')
    with np.load(open_pin(index['components'])) as arr:
        n,ids=select(arr,index,meta['rules'],opts)
        print(packed(dict(matches=n,selected=len(ids),schema='OD1-v1',catalog=sha(Z/'bank.json'))).decode())
        hold=arr['quarantine']
        for row in ids:
            i,j=divmod(row,4)
            g=load(data['parts'][i//512])['rows'][i%512]
            record=restore(bank,g,j,opts.floor,opts.native,opts.trace)
            record['uncertain_price']=bool(0<hold[i]<=opts.floor)
            print(packed(record).decode())
if __name__=='__main__':main()
