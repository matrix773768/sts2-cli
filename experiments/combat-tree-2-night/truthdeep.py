"""DEV diagnostic certificates. Never loaded at online search time."""
from oraclecases import *
def campaign():
    rows=oldrows()
    with lifted()as m,host()as u:
        for k,t in [('5777',6),('30210',5)]:
            key=k+'-full-'+str(t);g=adapt(rows[k])
            q=certificate(m,u,g,g.init,t,key,950000,False,155000000)
            print(key,summary(q),q['v'].get('nodes'),q.get('hi'))
def select():
    rows=oldrows()
    with lifted()as m,host()as u:
        g=adapt(rows['30210'])
        ans=candidate(m,u,g,g.init,[65,70,81],4,350000,35000000)
        save('compare/rwBoth.gz',ans)
        print(ans.get('lo'),ans.get('up'),len(ans['records']))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
