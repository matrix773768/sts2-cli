"""Verify permissions before opening any public root. Recompute all initial games and prefixes."""
import subprocess,sys,hashlib,gzip,json,csv
from guard9 import HERE,ROOT,OUT
def check():
    def run(p,*args):
        v=subprocess.run([sys.executable,'-B','-X','utf8',p,*args],check=True,capture_output=True)
        print(v.stdout.decode('utf8').strip(),v.stderr.decode('utf8').strip())
        return v.stdout
    home=HERE.parent/'panel-access-1'
    access=run(home/'access.py')
    run(home/'test_access.py','-v')
    hist=OUT/'kit/check_history.py'
    summary=run(hist,ROOT)
    cases=run(hist,ROOT,'--cases')
    assert cases.replace(b'\r\n',b'\n')==(OUT/'kit/CASES.csv').read_bytes().replace(b'\r\n',b'\n')
    (OUT/'history.txt').write_bytes(access+summary+cases)
def main():
    from common9 import inputs,store,authorized,verify_all
    rows=authorized()
    print('DEV',len(rows))
    data=inputs()
    found=[]
    for r,g,u in verify_all({v['rank']:v for v in data}):
        from roll8 import quote
        v=next(k for k in data if k['rank']==r['rank'])
        assert v['state']==list(map(str,g.init)) and v['code']==list(g.code)
        assert quote(g,g.init,u,'r',0)[0]['path']==v['path'] and not g.init[124]
        found.append(v['rank'])
    assert len(found)==240
    store('admit.json',found)
    print('reproduced',len(found))
if __name__=='__main__':
    check()
    main()
