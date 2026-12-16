"""Read RP9 via its original entry point. No writes to its archive."""
from domain10 import *
import subprocess
if __name__=='__main__':
    gate(500000000)
    outputs=[]
    for task in ([HERE/'rp10_reference.py'],[NINE/'rp_verify9.py','--local'],[NINE/'rp_verify9.py','--deep']):
        result=subprocess.check_output([sys.executable,'-B',*map(str,task)],text=True)
        print(result,flush=True)
        outputs.append(result)
    assert '3733 5248 3 82 164' in outputs[1] and '20960 isolated blocks 1' in outputs[1]
    assert '1568 matched' in outputs[2] and 'independent primary 48 0.0253906' in outputs[1]
    save(JOB/'previous.json',dict(outputs=outputs,archive=pin(NINTH/'closed.json'),
        manifest=sha(NINE/'results/manifest.json'),reference=sha(HERE/'rp10_reference.py'),at=now().isoformat()))
