"""Test the standalone page in a fresh, isolated headless Edge process. No live tabs."""
from trbase import *

def page(data):
    b=(H/'page.html').read_text('utf8').replace('__TRACE_JS__',(H/'browse.js').read_text('utf8'))
    return b.replace('__TRACE_DATA__',raw(data).decode().replace('<',r'\u003c'))
def run(tag):
    guard()
    assert tag.isalnum()
    src=page(read(PUBLIC))
    folder=HOME/'ui'/tag
    assert not folder.exists()
    put(folder/'index.html',src)
    env=dict(os.environ)
    env.setdefault('TRACE_EDGE',str(Path(os.environ['ProgramFiles(x86)'])/'Microsoft/Edge/Application/msedge.exe'))
    bundle=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'
    if bundle.is_dir():env.setdefault('TRACE_PLAYWRIGHT',str(bundle))
    subprocess.run(['node',str(H/'ui_run.cjs'),str(folder)],env=env,timeout=95,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    put(T/(tag+'.json'),dict(sha256=sha(src.encode()),browser='Edge headless',results=read(folder/'test.json')))
if __name__=='__main__':run(sys.argv[1])
