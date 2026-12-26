"""Windows file allocation, excluding directory, MFT and Git bookkeeping."""
import ctypes as c,msvcrt,sys,json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1];W=R.parent
BASE='41c621365e9949e303aff18b0a572ac101b14120'
roots=[W/'sts2-assets/experiment-logs/combat-solve-6/run01',H,R/'docs/combat-solve-6',W/'CombatLab25/kit/COMBAT-SOLVE-6']
def allocation(path):
    buf=c.create_string_buffer(32)
    f=c.WinDLL('kernel32',use_last_error=True).GetFileInformationByHandleEx
    with path.open('rb')as stream:
        if not f(c.c_void_p(msvcrt.get_osfhandle(stream.fileno())),1,buf,32):raise c.WinError(c.get_last_error())
    return int.from_bytes(buf.raw[:8],'little')
def measure():
    amounts={}
    for root in roots:
        amounts[root.relative_to(W).as_posix()]=sum(allocation(x)for x in root.rglob('*')if x.is_file())
    paths=[*list((R/'engine/combat-math-engine').rglob('*')),R/'engine/combat-math-engine.md']
    before=subprocess.check_output(['git','ls-tree','-rl',BASE,'--','engine/combat-math-engine','engine/combat-math-engine.md'],cwd=R,text=True)
    sizes=[int(x.split()[3])for x in before.splitlines()]
    amounts['shared_vs_base_4k_est']=sum(allocation(x)for x in paths if x.is_file())-sum(((v+4095)//4096)*4096 for v in sizes)
    amounts['zip_and_digest']=sum(allocation(x)for x in (W/'CombatLab25').glob('COMBAT-SOLVE-6-results.zip*'))
    return dict(total=sum(amounts.values()),parts=amounts)
if __name__=='__main__':print(json.dumps(measure()))
