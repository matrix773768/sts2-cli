"""Joint response of next-hand stock and newly enabled damage multipliers."""
import return_lab as lab
from return_lab import *
BASE_PATH=W/'conversion'
OPTIONS='D00,U00,W00,F00,D10,U10,W10,F10,V10,Y00,N00'
def recipe():
    raw=source()
    for x,y in [
        ('gen(frozen:bool,','gen(frozen:u8,'),('    frozen:bool,','    frozen:u8,'),
        ('(frozen && j==8)','(frozen&1!=0 && j==8)'),('!frozen && j==2','frozen&2==0 && j==2'),
        ("|b'C'|b'N'","|b'C'|b'N'|b'U'|b'W'|b'V'|b'Y'"),
        ("act.projected.frozen=matches!(tag[0],b'F'|b'H'|b'N');","act.projected.frozen=match tag[0]{b'F'|b'H'|b'N'|b'V'=>3,b'U'=>1,b'W'=>2,_=>0};"),
        ('let menu=if self.projected.frozen{','let menu=if self.projected.frozen!=0{'),
        ('        for &y in self.menus.options(s,keep).iter(){','''        let menu=if !live&&self.projected.frozen!=0&&self.arm!="V10"{
            self.projected.options(s,keep)
        }else{self.menus.options(s,keep)};
        for &y in menu.iter(){''')]:
        raw=once(raw,x,y)
    assert raw.count('self.arm=="N00"')==2
    return raw.replace('self.arm=="N00"','(self.arm=="N00"||self.arm=="Y00")')
def prepare():
    import inspect
    d=dict(vars(lab),BASE_DIR=BASE_PATH,inspect=inspect,source=recipe,MODES=OPTIONS)
    t=inspect.getsource(lab.build).replace('LOCK-RETURN','LOCK-CONVERT').replace('RETURN.md','CONVERT.md')
    exec(t,d)
    d['build']()
def measure():
    h=read(DOC/'LOCK-CONVERT.json')['hashes']
    assert digest(BASE_PATH/'probe.exe')==h['combat-frontier-2b/conversion/probe.exe']
    invoke=types.FunctionType(trial.execute.__code__,dict(vars(trial),ready=safe,W=BASE_PATH))
    full=types.FunctionType(sea.fullhp.__code__,dict(vars(sea),Z=BASE_PATH,execute=invoke,hp=lambda:validate()['hp']))
    orig={(int(x['a']),x['hp'],x['method']):x for x in rows(DOC/'RETURN-ROOT.csv')}
    out=[]
    for a in CELLS:
        for i in (0,4,8):
            if now()>HAND:return
            for x in full(a,'probe',OPTIONS,i):
                assert float(x['tail'])==0
                k=a,x['hp'],x['method']
                if k in orig:
                    for v in ('J','turns','segments','bid','initial','states'):assert x[v]==orig[k][v],(v,k)
                out.append(x)
    assert len(out)==8*12*len(OPTIONS.split(','))
    save(DOC/'CONVERT-ROOT.csv',out)
    ref=truth()
    cells=[]
    for a in CELLS:
        v={m:mean(float(x['J'])for x in out if x['a']==a and x['method']==m)-ref[a]for m in OPTIONS.split(',')}
        q=dict(a=a,**v)
        for t in ('00','10'):
            d,u,w,f=[v[c+t]for c in 'DUWF']
            q.update({'vulnerable'+t:(w-d+f-u)/2,'inflame'+t:(u-d+f-w)/2,'cross'+t:f-u-w+d})
        q.update(future_only=v['V10']-v['D10'],first=v['F10']-v['V10'],
            stock_full=v['D00']-v['D10'],stock_static=v['F00']-v['F10'],sampling_full=v['Y00']-v['D00'],sampling_static=v['N00']-v['F00'])
        cells.append(q)
    save(DOC/'CONVERT-CELLS.csv',cells)
    for f in q:
        if f!='a':print(f,round(mean(u[f]for u in cells),5))
if __name__=='__main__':
    if 'prepare'in sys.argv:prepare()
    else:measure()
