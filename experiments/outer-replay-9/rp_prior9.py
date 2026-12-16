"""Independently reproduce RP8 with its original module bindings in a clean interpreter."""
from domain9 import *
import subprocess
if __name__=='__main__':
    gate(500000000)
    results=[]
    for flag in ('--local','--deep'):
        output=subprocess.check_output([sys.executable,'-B',str(EIGHT/'rp_verify8.py'),flag],text=True)
        print(output,flush=True)
        results.append(output)
    assert '553 14932' in results[0] and 'worlds 47 delta -0.74844858' in results[0]
    assert '9612 matched' in results[1]
    save(JOB/'previous.json',dict(outputs=results,manifest=sha(EIGHT/'results/manifest.json'),
         close=pin(EIGHTH/'closed.json'),at=now().isoformat()))
