"""Reproduction entry points for a NEW directory with final code only.
Never overrides the archived evaluation or the run01 lock."""
from env5 import *
def main(args):
    assert OUT.name!='run01' and OUT.parent==LOG/'combat-nnue-5'
    guard()
    if args[0]=='arrive':
        import reach5,native5
        assert len(args)==3
        reach5.start=lambda tag:native5.start('live1')
        reach5.run('arrive',int(args[1]),int(args[2]))
    elif args[0]=='lock':
        assert len(args)==1 and not (OUT/'lock.json').exists()
        import lock5
        h=save('lock.json',lock5.policy())
        assert h!=digest(OUT.parent/'run01/lock.json')
        save('reproduction-lock.json',dict(run=OUT.name,sha=h))
        print(h)
    elif args[0]=='evaluate':
        import test5
        v=get('reproduction-lock.json')
        assert len(args)==3 and v['run']==OUT.name and digest(OUT/'lock.json')==v['sha']
        assert v['sha']!=test5.LOCK
        test5.LOCK=v['sha']
        test5.go(args[1],args[2])
    else:raise ValueError('command')
if __name__=='__main__':main(sys.argv[1:])
