"""Second-stage verification after the timing pilot. No bulk job in a timing window."""
from lab12 import *
def execute():
    while not (W/'matches/timings/order.json').exists():
        guard(False);time.sleep(8)
    print('timings closed',guard(False),flush=True)
    for command in ['cold12.py pilot timings','trace12.py','price12.py check opportunity','price12.py check shift']:
        print(command,flush=True)
        code=subprocess.call([sys.executable,'-B','-u',*command.split()],cwd=E)
        print(command,code,flush=True)
if __name__=='__main__':execute()
