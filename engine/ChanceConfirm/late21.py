"""Optional later-act diagnostics using the independently attested physical collector."""
from argparse import ArgumentParser

from paths21 import OUT, PREVIOUS, RAW, SPANS, check_domains, configure, cutoff, read, save
import late2


def run(phase,count,lanes,extended):
    late2.OUT=OUT/"later-extension" if extended else OUT
    late2.RAW=RAW
    stage="late-extra" if extended else "late"
    late2.DOMAINS={**late2.DOMAINS,"late":SPANS[stage]}
    late2.verify_domains=check_domains
    late2.configure=configure
    late2.cutoff=cutoff
    if phase=="census":
        dest=late2.OUT/"late-build.json"
        if not dest.exists():
            save(dest,read(PREVIOUS/"late-build.json"))
        late2.run(count or SPANS[stage][1],lanes,3)
    else:
        late2.probe()


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("phase",choices=("census","probe"))
    cli.add_argument("--count",type=int)
    cli.add_argument("--lanes",type=int,default=2)
    cli.add_argument("--extended",action="store_true")
    args=cli.parse_args()
    run(args.phase,args.count,args.lanes,args.extended)
