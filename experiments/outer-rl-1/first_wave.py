"""Preflight prefix parity and certified seed families for the initial policy."""
from orl_job import JOB, read, exclusive, open_pin, save
from cohort import supervise


def main():
    pilot = JOB/"panels/pilot4"
    assert read(pilot/"result.json")["full"]==21
    supervise("parity",4201000000,4,"legacy")
    verified = []
    for seed in range(4201000000,4201000004):
        ref,current = [read(open_pin(read(JOB/"panels"/name/f"{seed}.receipt.json")["file"]))["worlds"][0]
                       for name in ("parity","pilot4")]
        for key in ("tape","status","ledger","ordinary","metrics","deck","relics","choices","verified"):
            if key=="verified":
                assert ref[key]["tapes"]==current[key]["tapes"]
            else:
                assert ref[key]==current[key],(key,seed)
        verified.append(seed)
    save(JOB/"parity.json",dict(seeds=verified,physical_outside_and_short_tapes=True))
    for i in range(4):
        supervise(f"wave1-{i}",4201010000+384*i,384,roots=["route","card","rest","smith"],depth=10)


if __name__=="__main__":
    with exclusive("wave1"):
        main()
