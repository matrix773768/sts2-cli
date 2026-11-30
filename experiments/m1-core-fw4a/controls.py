"""Separate target encoding from cancellation masking on the already opened development panel."""
import sys
from pathlib import Path
from evaluate import WORLD,HERE,Runner,setup,job,panel,metrics,save,digest
from prepare import replace

BIN_DIR=WORLD/'fw4a-build/spire-engine/src/bin'
EXE=WORLD/'fw4a-build/target/release/fw4_controls.exe'


def main():
    if sys.argv[1]=='assemble':
        src=(BIN_DIR/'fw4a.rs').read_text(encoding='utf8')
        src=replace(src,'|"watch"','|"watch"|"guard-only"|"targets-only"')
        src=replace(src,'let repair=job.contract=="repair";',
                    'let repair=matches!(job.contract.as_str(),"repair"|"targets-only");')
        src=replace(src,'let block=repair && nav.mask_cancel(&o);',
                    'let block=matches!(job.contract.as_str(),"repair"|"guard-only") && nav.mask_cancel(&o);')
        src=replace(src,'(repair || job.contract=="watch")','matches!(job.contract.as_str(),"repair"|"watch")')
        (BIN_DIR/'fw4_controls.rs').write_text(src,encoding='utf8')
        return
    import json
    dev=json.loads((HERE/'development.json').read_bytes())
    _,runner=setup('20M')
    runner.exe=EXE
    result={}
    for contract in ('legacy','guard-only','targets-only','repair'):
        jobs=[dict(job(83000000+i,i,mode='greedy'),contract=contract) for i in range(64)]
        m=metrics(panel(runner,jobs))
        if contract in ('legacy','repair'):
            assert json.loads(json.dumps(m))==dev['20M-'+contract]
        result[contract]=m
    save('mechanism-controls.json',dict(model='20M',worlds=[83000000,64],engine=digest(EXE),results=result))


if __name__=='__main__':main()
