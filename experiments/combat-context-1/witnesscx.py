"""Trace the largest improvements, failures and same-value rank reversals after freezing."""
from tablecx import *
def build():
    a=result('locked')
    by={}
    for key,j,i,m,y,b,d,first,act,chosen,err,p in a['witness']:
        t=by.setdefault((key,j,i),dict(key=key,side=j,i=i,base=b,deep=d,first=first,best=chosen,p=p))
        t[m]=act;t[m+'dy']=y;t[m+'loss']=err
    def quality(t):return t['fitloss']-t['V4loss']
    def gap(t):return abs(t['base']-t['deep'])
    ordered=sorted(by.values(),key=quality)
    chosen=[]
    for tag,order in [('gain',ordered[::-1]),('loss',ordered),('tiny',ordered[::-1]),('exception',ordered)]:
        for r in order:
            if any(x['key']==r['key']for x in chosen):continue
            if tag=='tiny'and (gap(r)>.5 or r['V4']!=r['best']):continue
            if tag=='exception'and r['first']!=r['best']:continue
            if not quality(r):continue
            row=source('h',r['key'])['data']['arms'][r['side']]['rows'][r['i']][-1]
            if len({x[1]for x in row['menu']})<2:continue
            if tag in ('gain','exception')and not any(x[4]for x in row['menu']):continue
            chosen.append(dict(tag=tag,**r));break
    proofs=[]
    book=get('orders/h.gz')
    for row in chosen:
        q=row['key'];i=row['i'];j=row['side']
        rule=next(r for r in book[q]if r[:4]==[j,0,0,3])
        arm=source('h',q)['data']['arms'][j]; assert i in rule[-1]
        for order,k in enumerate([i]+rule[-2]):
            b=arm['rows'][k][-1]
            proofs.append(dict(tag=row['tag'],key=q,j=j,row=k,role='sender'if order else 'target',state=' '.join(map(str,b['pub']['x'])),
               hand=' '.join(t[0]+('/'+str(t[1])+'/'+str(t[2]))for t in b['pub']['h']),first=b['first'],best=b['chosen'],
               menu=json.dumps(b['menu'],separators=(',',':')),bills=json.dumps(b['bills'],separators=(',',':'))))
        info(row['tag'],q,row['V4'],row['best'],row['first'],round(quality(row),3))
    report('WITNESS',proofs);report('DECISIVE',chosen)
    history=[dict(zip(a['fields'],r))for r in a['sparse']if r[0]in ['w0751Boss-1','w0592Boss-0']and r[2]==3 and r[3]in ['V4','fit','oracle','V0']]
    report('CASES',history)
    entry=[]
    for k in ['V3','V4','V4D','fit']:
        for name,rows in [('all',ordered),('small switch',[r for r in ordered if gap(r)<=.5 and r['best']!=r['first']]),
                          ('switch',[r for r in ordered if r['best']!=r['first']]),('stable',[r for r in ordered if r['best']==r['first']])]:
            entry.append(dict(m=k,scope=name,rows=len(rows),change=sum(r[k]!=r['first']for r in rows),
                 match=sum(r[k]==r['best']for r in rows),cheaper=sum(r[k+'loss']+1.e-8<r['fitloss']for r in rows),
                 worse=sum(r[k+'loss']>r['fitloss']+1.e-8 for r in rows),correct=sum(r[k+'loss']<=1e-8 for r in rows)))
    report('FLIPS',entry)
if __name__=='__main__':build()
