from compact12 import *
def run():
    rows=[];dev=api.cohort('dev',192)
    with closing(Compact())as h:
        for c,j,e,bars,*_ in get('dev/scan192.gz'):
            if not bars:continue
            req,_=oldmath.sample('dev',*dev[c][j])
            f,=h.p(**req,init=True,history=True)
            b=f['board']
            rows.append(dict(cell=c,j=j,foe=e,bars=bars,slots=b['potion_slots'],pot=b['potions'],energy=b['energy'],cap=b['max_energy'],
                hand=len(b['hand']),phase=b['phase'],relics=list(dict(b['relics'])),deck=[a['kind']for a in f['deck']]))
    save('dev/features.gz',orjson.dumps(rows))
if __name__=='__main__':run()
