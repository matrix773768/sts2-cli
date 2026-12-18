"""Regression of the listener boundary. No scoring on the rejected entrances."""
from rp_repair import *
import rp_verify
def main():
    safe();rp_verify.setup('main')
    verified=[];issues=[]
    for t in load(read(Z/'lock.json')['dispatch'])[:18]:
        ref=pin(Z/'main/worlds'/(t['unit']+'.json.gz'))
        row=rp_verify.check(ref);verified.append(row)
        if t['arm']=='natural':print(t['unit'],row['trimmed'],len(row['opening']),flush=True)
    for u in ['5d230f8abb4c2a96a54b','9e17a498244c5c19a3e3','8b5598725de32cb59d35']:
        x=obj(Z/'main/worlds'/(u+'.json.gz'))
        assert x['status']=='loader' and not x['started']
        q,m,f=corrected(x['assignment'],worker.pre)
        issues.append([u,sig(q),f['entry']['hp'],f['opening']['hp']])
    print(put(Z/'gate.json.gz',dict(checks=verified,issues=issues)))
if __name__=='__main__':main()
