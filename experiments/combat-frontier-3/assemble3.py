"""Preserve all built binaries. Replace only the research bin's entry function."""
from lab3 import *
import runpy,inspect
source=runpy.run_path(str(X/'build3.py'))
def assemble(tag,extra=''):
    body=(X/'planner.rs').read_text('utf8')
    body=body.replace('||run(&input)','||play3(&input)')
    body+='\n'+(X/'native3.rs').read_text('utf8')+'\n'+extra
    code=inspect.getsource(source['build'])
    locate="        write('src/bin/'+f.name,f.read_bytes())"
    assert code.count(locate)==1
    src=code.replace(locate,"        data=body.encode() if f.name=='planner.rs' else f.read_bytes()\n        write('src/bin/'+f.name,data)").replace('(out/f.name).write_bytes(f.read_bytes())','(out/f.name).write_bytes(data)')
    env=dict(source,body=body)
    exec(src,env);env['build'](tag)
if __name__=='__main__':assemble(sys.argv[1])
