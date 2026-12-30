from envcx import *
import compile2
once=compile2.once
def get(k):
    d=read(OUT/k)
    if k=='start.json':d['deps']=d['metadata']
    return d
build=types.FunctionType(compile2.build.__code__,globals())
def embed(online=False):
    return 'mod context {\n'+(HOME/'feature.rs').read_text('utf8')+'\n'+((HOME/'network.rs').read_text('utf8')if online else '')+'\n}\n'
def make(tag):
    if tag.startswith('view'):
        v={'tree9.rs':embed()+(HOME/'broker.rs').read_text('utf8')}
    elif tag.startswith('grid'):
        import livepatch
        v=livepatch.ref()
    else:
        import buildro
        from livepatch import patch
        v=patch(buildro.source(),embed(True))
    build(tag,v)
if __name__=='__main__':make(sys.argv[1])
