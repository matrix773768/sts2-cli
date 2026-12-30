"""Post-lock compatibility patch. The frozen H executable remains untouched."""
from nativecx import *
from fixedcx import locked
import runpy,compile2
def build(tag):
    locked()
    d=OUT/'bin/local'
    files={}
    for name,h in read(d/'pin.json')['generated'].items():
        assert digest(d/name)==h
        files[name]=(d/name).read_text('utf8')
    files['math12.rs']=compile2.once(files['math12.rs'],'    self.apply_cx();',
                  '    if self.pool12.is_some(){self.apply_cx();}')
    runpy.run_path(str(HOME/'builder.py'))['build'](tag,files)
def hcheck(tag,lane,total):
    locked()
    selected=roots('h')
    with settingcx('V4'),closing(Client(tag))as client:
        for i,r in enumerate(selected):
            if i%int(total)!=int(lane):continue
            key=r['key'];path=f'guard/{key}.gz'
            if (OUT/path).exists():continue
            base=get('live/trial/'+key+'.gz')['runs']['V4']['s']
            h=ask(client,r)['s']
            for a in (base,h):
                del a['work']
                if a['ss']:del a['ss']['elapsed']
            assert base==h,key
            save(path,orjson.dumps(dict(key=key,sha=sha(raw(h)),checked=True,build=tag)))
    info(tag,lane,'matched')
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    elif sys.argv[1]=='h':lanes(3,'part',sys.argv[2])
    else:hcheck(*sys.argv[2:])
