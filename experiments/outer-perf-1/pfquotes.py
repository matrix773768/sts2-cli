"""Apply existing REP quote admission, including explicit non-executed public mismatches."""
from pfbase import *
def account(rows,k,counts):
 good=0;rejected=0
 for row in rows:
  for v in row['samples']:
   if v['verified']is True:
    assert not v.get('failure') and v['status']!='ConditionalPublicMismatch'
    good+=1;continue
   assert v['verified']is False and v['status']==v.get('failure')=='ConditionalPublicMismatch'
   assert v['rejected_public_fields']==['top']and not row['applied']
   assert not v['actions'] and not v['physical']and not v['search']and 'proof'not in v
   if k=='b':assert row['quote']is None
   else:assert row['estimates']=={}and row['chosen']==row['actor']
   rejected+=1
 assert good==counts.get(k+'_submitted',0)==counts.get(k+'_passed',0)
 assert good+rejected==sum(len(v['samples'])for v in rows)
 return good,rejected
def negatives():
 import copy
 marks={}
 for k in 'bc':
  row=dict(applied=False,actor=0,chosen=0,quote=None,estimates={},samples=[dict(verified=False,status='ConditionalPublicMismatch',failure='ConditionalPublicMismatch',physical=0,actions=[],search=0,rejected_public_fields=['top'])])
  assert account([row],k,{})==(0,1)
  for name,mod in [('applied',dict(applied=True)),('estimate',dict(quote=1,estimates={1:2})),('step',dict(samples=[dict(row['samples'][0],actions=[1])])),('verification',dict(samples=[dict(row['samples'][0],verified=True)])),('missing',{})]:
   try:account([dict(row,**mod)],k,{k+'_submitted':1}if name=='missing'else {})
   except AssertionError:marks[k+'_'+name]=True
   else:raise ValueError(name)
 return marks
