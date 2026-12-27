from trees import *
def check():
    rows=[]
    arms=['C110','C130','R130','A2']
    with service(BUILD) as h,service(OLD) as u:
        for k in [0,1]:
            for i,r in enumerate(pilot()):
                if r['room']!='Normal':continue
                salt=number('calibration',k,r['key'])
                j=(k+i)%len(arms)
                for a in arms[j:]+arms[:j]:
                    b=policy(h,u,r,a,salt)
                    save('cal/'+r['rank']+'-'+str(k)+a+'.gz',b)
                    rows.append(dict(rank=r['rank'],tail=k,a=a,**info(b,a)))
    table('CALIBRATE.csv',rows)
    for a in arms:print(a,*[round(mean(r[k] for r in rows if r['a']==a),3) for k in ('ms','cpu','d2','d3','failed')])
if __name__=='__main__':check()
