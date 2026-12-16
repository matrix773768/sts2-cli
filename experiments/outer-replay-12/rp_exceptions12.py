"""Summarize evidence from rejected shards. Never repair, interpret as a defeat, or substitute."""
from domain12 import *
from rp_table12 import *
from rp_native12 import done
from rp_cross12 import GROUPS
import re
def board(err):
 s=next(i for i in err.splitlines() if i.startswith('C-end step=')).split('expected=')[1]
 z,n=json.JSONDecoder().raw_decode(s)
 raw=s[s.index('{',n):-1]
 raw=re.sub(r'(Array|Object) ', '', raw)
 raw=re.sub(r'(?:(?:String|Number|Bool))\(("(?:[^"\\]|\\.)*"|-?[0-9.]+|true|false)\)',r'\1', raw).replace('Null','null')
 b=json.loads(raw)
 return z,b

def compare(e):
    a,b=board(e)
    def counts(key,v):
        if key=='bag':return Counter({c['kind']:sum(t for q,t in v if q['kind']==c['kind']) for c,n in v})
        return Counter(q['kind'] for q in v)
    changes={}
    for k in sorted(a):
        if a[k]==b[k]:continue
        if k in ('bag','discard','top','exhaust','hand','bottom'):
            old=counts(k,a[k]);new=counts(k,b[k])
            changes[k]=dict(lost=old-new,added=new-old)
        else:changes[k]=dict(expected=sig(a[k]),reached=sig(b[k]))
    return changes
def run():
    out=[]
    for g in GROUPS:
        for r in fast(done(g))['refs']:
            if not r['path'].endswith('.missing'):continue
            data=fast(open_pin(r));body=fast(open_pin(data['partial']))
            t=body['cfg']['task'];i,key=divmod(data['n'],t['n'])
            row=dict(phase=g,seed=t['seed'],id=t['id'],enemy=t['enemy'],attempt=t['moves'][i],key_index=key,
                completed_before_error=data['n'],scheduled=len(t['moves'])*t['n'],reason=data['reason'],
                evidence=data['partial']['sha256'],confirmation=g in ('A','B','TA','TB'))
            if data['reason']=='native C-end board disagreement':
                row['change']=compare(body['error'])
            out.append(row)
    emit('technical.json',out)
    print('unresolved batches',len(out),flush=True)
if __name__=='__main__':
    gate(0,False)
    run()
