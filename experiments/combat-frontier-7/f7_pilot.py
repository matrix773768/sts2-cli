"""Run and read a matched development check before locking the main experiment."""
import subprocess,sys,os
from scores7 import *
ORDER='P,T,N,C,Fast,Plan,Uniform,More,Gap,Blind,Extra'
def ring(label,group,order,rev):
    subprocess.run([sys.executable,'-B','-X','utf8',str(X/'ring7.py'),label,'cold7'if rev else 'quick1',
        group,order,str(int(rev))],check=True,cwd=X)
def proof(name,group,order,first,second):
    subprocess.run([sys.executable,'-B','-X','utf8',str(X/'truth7.py'),name,group,first+'/'+order,second],check=True,cwd=X)
def test(label='bench',group='tune',task='run'):
    first=label;second=label+'B';check=label+'Full'
    if task=='run':
        ring(first,group,ORDER,0)
        ring(second,group,ORDER,1)
    if task in ('run','proof'):proof(check,group,ORDER,first,second)
    if task in ('run','proof','stats'):
        arms=ORDER.split(',')
        rows=rows_at([first,second],group,arms,check)
        data={(r['id'],r['arm']):r for r in rows};roster={r['id']:r['cell']for r in rows}
        tally=cost(data,roster,arms)
        for key in ('all','hard'):
            for q in tally:
                if q['order']=='both'and q['scope']==key:
                    print(key,q['arm'],*(round(q[t],3)for t in ('mean','total','T','P','maxP')))
        if group=='tune':
            table(label.upper()+'_CLOCKS',tally)
            table(label.upper()+'_TUNE',cellwise(data,roster,arms,[('Plan','Uniform')])[0])
if __name__=='__main__':test(*sys.argv[1:])
