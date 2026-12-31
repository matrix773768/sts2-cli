from bench4 import *
def options(mode=4,**kw):
    full=dict(K,research=mode,far=2,advance=24,bonus=4,live=5)
    return dict(full,**kw)
profiles={m:options(i)for i,m in enumerate(['H','Q','R','F'],1)}
if __name__=='__main__':
    run('sapling','sapling',profiles,range(12),verify=True)
