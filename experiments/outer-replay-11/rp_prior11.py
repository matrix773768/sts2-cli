"""Read-only audit of prior results and supplied independent reference."""
from domain11 import *
import subprocess
if __name__=='__main__':
    gate(400000000)
    outputs=[]
    for task in ([HERE/'rp11_reference.py','--rp10',TEN/'results'],[TEN/'rp_verify10.py','--local'],[TEN/'rp_verify10.py','--deep']):
        result=subprocess.check_output([sys.executable,'-B',*map(str,task)],text=True)
        print(result,flush=True)
        outputs.append(result)
    assert 'separate M8-X8 0.85938' in outputs[0] and 'all selections' in outputs[1] and '4965 matched' in outputs[2]
    save(JOB/'previous.json',dict(outputs=outputs,archive=pin(TENTH/'closed.json'),
        manifest=sha(TEN/'results/manifest.json'),reference=sha(HERE/'rp11_reference.py'),at=now().isoformat()))
