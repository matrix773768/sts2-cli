"""Paired production benchmarks for the compact native boundary and warm independent audit."""
import datetime
import argparse
import gzip
import json
import os
import time

from fast1_paths import ARMS,OUT,PANEL,RAW,save,sha,ASSET
from measure import config,verify_pins
from evidence import read


def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--lanes',nargs='+',type=int,choices=(1,8,16),default=[16,8,1])
    lanes=parser.parse_args().lanes
    verify_pins()
    for entry in read(OUT/'build-compact.json').values():
        assert sha(ASSET/entry['binary'])==entry['sha256']
    deadline=datetime.datetime.fromisoformat(os.environ['FAST1_DEADLINE']).timestamp()
    refs={(arm,s):RAW/'experience'/f'formal-{arm}-1-original-0-32'/'pass-1'/f'{s}.json.gz'
          for arm in ARMS for s in PANEL}
    deferred=[]
    for n in lanes:
        if n==1:
            # Cover each budget once before the longer single-lane reverse pass.
            pairs=[(a,r) for r in (0,1) for a in (list(ARMS)[::-1] if r else ARMS)]
        else:
            pairs=[(a,r) for a in ARMS for r in (0,1)]
        for arm,rep in pairs:
            rounds=4 if n==16 else 2
            for mode in (('compact','original') if rep else ('original','compact')):
                name=f'compact-{arm}-{n}-{mode}-{rep}'
                dest=OUT/(name+'.json')
                if dest.exists():
                    continue
                baseline=read(OUT/f'formal-{arm}-{n}-original-{rep}-32.json')['batches']
                estimated=baseline[0]['wall']+(rounds-1)*baseline[1]['wall']
                opposite=OUT/f'compact-{arm}-{n}-{mode}-{1-rep}.json'
                if opposite.exists():
                    estimated=sum(b['wall'] for b in read(opposite)['batches'])
                final_pair=(n==1 and rep==1 and arm=='A32' and opposite.exists())
                reserve=(145 if mode=='original' else 185) if final_pair else 245
                if time.time()+max(estimated*1.15,30)+reserve>deadline:
                    deferred.append(name)
                    continue
                result=config(arm,mode,n,PANEL,rounds,experience=name)
                certified=0
                for ix,b in enumerate(result['batches']):
                    for r in b['rows']:
                        packet=RAW/'experience'/name/f'pass-{ix}'/f"{r['seed']}.json.gz"
                        expected=refs[arm,r['seed']].read_bytes()
                        actual=packet.read_bytes()
                        assert len(actual)==r['clock']['archive_bytes']
                        if expected!=actual:
                            assert json.loads(gzip.decompress(expected))==json.loads(gzip.decompress(actual))
                        certified+=1
                result['compared_experiences']=certified
                save(dest,result)
                print(name,[round(len(PANEL)/b['wall'],2) for b in result['batches']],flush=True)
    save(OUT/'compact-schedule.json',dict(lanes=lanes,order='each arm original/compact then compact/original',
                                        deferred=deferred,deadline=deadline))


if __name__=='__main__':
    run()
