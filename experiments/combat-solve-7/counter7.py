from risk7 import *
from lock7 import locked
def run():
    locked();p=Probe('g3');cases=[]
    for name,add,seq in [
        ('taunt',['ViciousCard','Taunt'],['ViciousCard','Taunt']),
        ('thunder',['ViciousCard','Thunderclap'],['ViciousCard','Thunderclap']),
        ('upper',['ViciousCard','Uppercut'],['ViciousCard','Uppercut']),
        ('weak',['ViciousCard'],['ViciousCard','Bash']),
        ('rupture',['InfernoCard','RuptureCard'],['RuptureCard','InfernoCard',0]),
        ('trance',['BattleTrance',H1],[H1,'BattleTrance']),
        ('blockwave',[J,'IronWave'],[J,'IronWave']),
        ('strike',['SetupStrikeCard',H1],[H1,0,0]),
        ('spite',['Spite',U],[U,D1,'Spite']),
        ('unrelenting',[L1,'Unrelenting'],[L1,S,S,'Unrelenting']),
        ('retrieve',['AggressionCard','Dismantle'],['AggressionCard','Dismantle',0]),
        ('turnblock',['BarricadeCard','Impervious'],['BarricadeCard','Impervious',0]),
        ('juggernautwall',[J,'BloodWall'],[J,'BloodWall']),
        ('rage',[J,'RageCard'],[J,'RageCard',S,D1]),
    ]:
        with worker7('b1')as u:
            try:z=execute(p,u,name,add,seq,[],[]);print(name,'matched')
            except Exception as e:
                ctx=e.__traceback__.tb_next.tb_frame.f_locals
                z=dict(name=name,error=traceback.format_exc()[-2100:],**{k:ctx[k]for k in ('inp','tape','frames','i','j','s','a')if k in ctx})
                print(name,z.get('j'),z['error'][-145:])
            cases.append(z)
    p.close();save('counter.gz',cases)
if __name__=='__main__':run()
