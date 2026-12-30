from matrix import *
def choices(c):
    return [0,1,2,config(c)[1]+3]
def nomination(c):
    raw=call(c,'nom',12,6,12,'sim')
    (W/f'CN-{c}.csv').write_text(raw,'utf8')
    return {int(r[1]):int(r[2])for r in csv.reader(raw.splitlines())if r[0]=='NOM'}
def lockL():
    stamp('L',dict(dev='16-19',test='20-23',modes='A1,A2,clock, K0 K1 K2 Kspecial',cap=1,sim='12 paired fresh virtual paths per public root before initial hand. Deny in T1..3. A1 lookahead 2, choose largest signed total extra cost tie S D B special. Reuse chosen resource only within that root; compare K-special, uniform equal 4-way mixture, cheapest A1 and primary A2. Full true-deal independent evaluation for each fixed arm, no selection from outcomes.',track='first future pair conditions hand 2 on tracked count in hand 1. If tracked P,R,F arrives, allow true reveal or activation before projected continuation. Untracked future bonus draw suppressed; current real reveal always exact.',budget='6, depths12 and16, no strict takeover',changes='4-future pilot: tracking one count alone barely changed special-only choices. Restore physical triggered reveal/activation on selected resource before transfer.'),[])
def runL():
    for c in range(16,24):
        print(c,nomination(c))
        sweep(c,6,'A1,A2,clock,'+','.join('K'+str(q)for q in choices(c)),'L')
    collect('L',range(16,24),[6],[12,16])
    keyresults()
def keyresults():
    r=rows(W/'L-roots.csv');ans=[]
    for c in range(16,24):
        den=list(csv.reader((W/f'CN-{c}.csv').read_text().splitlines()))
        for x in den:
            if x[0]!='NOM':continue
            hp,k,n,work,us=map(int,x[1:])
            root={z['mode']:float(z['regret'])for z in r if int(z['cell'])==c and int(z['hp'])==hp}
            val={j:root['K'+str(j)]for j in choices(c)}
            for j,v in val.items():
                b=[r for r in den if r[0]=='ABLATE' and int(r[1])==hp and int(r[3])==j]
                assert len(b)==n
                ans.append(dict(cell=c,hp=hp,j=j,pick=k,selected=int(j==k),n=n,base=sum(int(r[4])for r in b)/n,denial=sum(int(r[5])-int(r[4])for r in b)/n,seen=sum(int(r[6])for r in b),used=sum(int(r[7])for r in b),no_use=sum(int(r[6])>0 and r[7]=='0'for r in b),us=us,work=work,A1=root['A1'],A2=root['A2'],tracked=v,sim=val[k],simple=val[choices(c)[-1]],random=statistics.mean(val.values()),oracle=min(val.values()),gain=root['A1']-v))
    save(D/'KEY.csv',ans)
if __name__=='__main__':globals()[sys.argv[1]]()
