"""Isolate the U5313 logits consumer on the full A32 development panel."""
from fast1_paths import ARMS,BUILD,OUT,PANEL,RAW,save,sha
from evidence import read
from measure import config


def main():
    name=ARMS['A32'][1]+'.exe'
    prior=read(OUT/'build-pre-actor.json')['A32']
    assert sha(BUILD/'pre-actor-bin'/name)==prior['sha256']
    final=read(OUT/'build.json')['A32']
    assert sha(BUILD/'bin'/name)==final['sha256']
    for rep in (0,1):
        for mode in (('optimized','pre-actor') if rep else ('pre-actor','optimized')):
            key=f'ablation-A32-16-{mode}-{rep}'
            dest=OUT/(key+'.json')
            if dest.exists():
                continue
            result=config('A32',mode,16,PANEL,2,experience=key)
            for i,b in enumerate(result['batches']):
                for r in b['rows']:
                    f=f"{r['seed']}.json.gz"
                    assert read(RAW/'experience'/key/f'pass-{i}'/f)==read(
                           RAW/'experience'/'formal-A32-1-original-0-32'/'pass-1'/f)
            save(dest,result)
            print(key,[round(len(PANEL)/b['wall'],2) for b in result['batches']],flush=True)


if __name__=='__main__':
    main()
