"""Check closed blocks only. No interaction with producer, engine, or any policy."""
import od_extract as audit
from od_build import Y,time,digest,check
import msvcrt
def main():
    with (Y/'reader.lock').open('a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        last=None
        while True:
            check()
            parts=list((Y/'runs').glob('confirm-*/[0-9]*.json'))
            if last!=len(parts):
                audit.run()
                last=len(parts)
            if (Y/'confirm.json').is_file():
                audit.run()
                return
            if (Y/'stop').exists() or list((Y/'incidents').glob('*.json')):return
            time.sleep(12)
if __name__=='__main__':main()
