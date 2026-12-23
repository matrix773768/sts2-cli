"""Auditor only. Restore signed B, C and search receipts via the original trace interface."""
from foundation import *
from reader import Dataset
def restore(session,record):
 assert record['ok'] and record['read']['verification']=='FULL'
 ref=record['ref'];p=(V if record['source']=='BV8'else U)/ref[2]
 assert p.stat().st_size==ref[4]and fh(p)==ref[3]
 a=read(p)
 assert a['verified'] and a['arm']=='L'and not a['forced']and not a['model']
 w,r=session.actual(a['seed'],trace=True)
 assert r['verified'] and r['signature']==a['signature']==record['read']['signature']
 for k in ['maps','tape','rows','settled','cards','ov_end','ov_fights','od_entries','act2_milestones','hash']:assert a['world'][k]==w[k]
 assert r['proof']['counts']==a['proof']['counts'] and r['proof']['boundary']==a['proof']['boundary']
 assert r['model_requests']==[v for v in a['model_requests']if v['kind']!='card']
 out=[];totals=Counter()
 for f,edge in zip(w['settled'],w['ov_fights'],strict=True):
  start=f['entry_step'];stop=start+len(f['actions'])
  def between(rows):return [z for z in rows if start<=z['step']<stop]
  item=dict(fight=f,entry=edge,search=between(w['search_log']),signature=r['signature'],counts={})
  for s in 'bc':
   item[s]=between(r[s+'_receipts'])
   receipts=[v for row in item[s]for v in row['samples']]
   assert all(o['verified']for o in receipts)
   totals[s]+=len(receipts);item['counts'][s]=len(receipts)
  out.append(item)
 for k in 'bc':assert totals[k]==r['proof']['counts'].get(k+'_passed',0)
 return out
def cold(name,indices):
 from OuterRoute import Official
 ds=Dataset(name);rows=[]
 with Official()as official:
  for i in indices:
   rec=ds.record(i)
   trace=restore(official,rec)
   plays=ds.hands(i);summary=[]
   for it in trace:
    f=it['fight'];t=f['entry_step']
    turns={z[2]for z in plays if t<=z[0]<t+len(f['actions'])}
    summary.append([t,len(turns),len(f['actions']),len(it['search']),it['counts']['b'],it['counts']['c']])
   rows.append(dict(snapshot=ds.hash,position=i,raw=rec['ref'][3],signature=rec['read']['signature'],hands=sig(plays),steps=len(plays),rooms=summary))
 return rows
if __name__=='__main__':
 result=cold(sys.argv[1],[int(x)for x in sys.argv[2:]])
 print([(r['position'],len(r['rooms']),r['steps'],r['signature'])for r in result])
