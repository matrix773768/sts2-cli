from wire7 import *
from tests6 import playcard
def verify(p,u,row,name,arm):
    inp=row['inp'];f,=p(**inp)
    g=Game7(f);s=g.init;hp=f['board']['hp'];tape=[];events=[]
    if g.pp:poolcheck(u,g)
    def do(i):
        nonlocal f,s,hp
        menu=compare7(g,s,u,f);a=next(k for k,v in menu.items()if v==i)
        tape.append(i);before=s;nf,=p(actions=[i])
        s,c,w,d=edge7(g,s,a,u,hp,nf)
        if s:compare7(g,s,u,nf)
        events.append([sha(raw(f)),a,i,c,w,d,sha(raw(nf)),nf.get('board',{}).get('powers'),nf.get('board',{}).get('energy')])
        hp-=c;f=nf
    if g.pp:
        for ix in row['tape'][:1]:do(ix)
        assert not f['board']['powers']
        do(3 if arm=='skip'else row['pick'])
        assert not f['board']['powers']
        if arm=='skip':assert not s[139] and s[41]==0
        else:assert list(powers7())[s[139]-65]==name and s[41]
        if arm=='delay':
            for i in range(6):
                do(f['detail'].index('EndTurn'))
                if not s or playcard(f,name):break
    before=f['board']['energy']if s else None
    played=False
    if arm!='skip'and s and playcard(f,name):
        do(playcard(f,name)[0]);played=True
        if g.pp:assert not s[139]
        assert f['board']['powers']==row['powers']
        if arm=='grant':assert before==f['board']['energy']
    if arm not in ('skip','delay'):assert played
    if s and played:
        if name in ('JuggernautCard','Unmovable','BarricadeCard'):
            js=playcard(f,'DefendIronclad')
            if js:do(js[0])
        if name in ('ViciousCard','CrueltyCard'):
            js=playcard(f,'Bash')
            if js:do(js[0])
    if s:do(f['detail'].index('EndTurn'))
    return dict(arm=arm,name=name,tape=tape,events=events,played=played,energy=before)
def test(tag):
    pins();p=Probe('g3');out=[];err=[]
    t=read(Z/'lead.gz')
    try:
        for k,r in t['rows'].items():
            with worker7(tag)as u:
                for arm in ['deck','upgrade','grant','delay','skip']:
                    row=t['decks'][k+'+'*(arm=='upgrade')]if arm in ('deck','upgrade')else r
                    try:out.append(verify(p,u,row,k,arm))
                    except Exception as e:
                        tb=e.__traceback__;fields={}
                        while tb:
                            ctx=tb.tb_frame.f_locals
                            if tb.tb_frame.f_code.co_name in ('verify','do'):
                                fields.update({i:ctx[i]for i in ('f','nf','tape','events','s','a','before')if i in ctx})
                            tb=tb.tb_next
                        z=dict(name=k,arm=arm,inp=row['inp'],exception=traceback.format_exc()[-1600:],**fields)
                        err.append(z)
                        if len(err)<5:print(k,arm,z['exception'][-680:])
                        if u.p.poll()is not None:break
    finally:p.close()
    print(len(out),Counter((r['arm'],r['played'])for r in out),len(err),Counter(v['name']for v in err))
    save('test/'+tag+'.gz',dict(ok=out,errors=err))
if __name__=='__main__':test(sys.argv[1])
