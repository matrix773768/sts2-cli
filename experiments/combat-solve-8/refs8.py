"""Verified real prefix and native comparison contracts, without loading either policy into math."""
from ctx8 import *
def packages():
    sys.path.insert(0,str(R/'experiments/combat-kernel-1'))
    import common25 as c,bench25 as bb
    cfg=[bb.config(k,False)for k in ('P','RC')]
    assert cfg==read(L/'combat-optimal-4/run01/lock.json')['confirmation_lock']['code_and_weights']['cfg']
    assert [v['cap']for v in cfg]==[192,2816]
    binary=read(L/'combat-kernel-2/run01/build/h2/meta.json')['binary']
    assert c.fh(c.A/binary['path'])==binary['sha256']
    return c,bb,cfg,binary
def inspect8():
    preflight()
    import pilot6
    catalog,files=pilot6.extract()
    assert files==read(L/'combat-solve-6/run01/pre.json')['source']
    c,b,cfg,binary=packages()
    t=read(c.U/'build.json')
    pools={}
    for name in ('Attack','Skill','Power','Colorless'):
        pools[name]=[r[2]for r in catalog if ('Colorless'if r[0]=='white'else r[1])==name]
    assert list(map(len,pools.values()))==[33,27,18,51]
    assert 'Stoke'in pools['Skill']and 'Discovery'in pools['Colorless']
    modules={n:str(Path(m.__file__).relative_to(R))for n,m in sys.modules.items()if hasattr(m,'__file__')and m.__file__ and Path(m.__file__).is_relative_to(R) and not Path(m.__file__).is_relative_to(H)}
    for mod in [c,c.eng,c.lab,c.poentry]:
        print(mod.__name__,mod.__file__)
    print(t.keys(),binary,cfg)
    print('build',str(t)[:430])
    r=next(r for r in authorized()if r['part']=='build')
    x=actual([r])[r['entry']]
    print('req',x.keys(),x['request'].keys(),'header',x['r'].keys())
    save('contracts.json',dict(pools=pools,files=files,host={d:hashfile(R/d)for d in sorted(set(modules.values()))},configs=cfg,bin=binary,
                          build=hashfile(c.U/'build.json'),lock=hashfile(L/'combat-optimal-4/run01/lock.json')))
if __name__=='__main__':inspect8()
