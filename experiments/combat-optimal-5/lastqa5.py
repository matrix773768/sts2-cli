from morelast5 import *
def go(ver,tag,n,first):
    enable()
    env=vars(whiteqa5).copy()
    env['WHITE']=LAST
    src=inspect.getsource(whiteqa5.check).replace('63800,88700',f'{first},{first+n}')
    exec(src,env)
    env['check'](ver,tag,n)
if __name__=='__main__':go(*sys.argv[1:3],*map(int,sys.argv[3:]))
