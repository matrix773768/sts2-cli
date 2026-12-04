"""Command-line phases for R's native paired experience and frozen readout."""

import sys

from contract import OUT, read
from reveal_data import k_pilot, label, scan


def main(args):
    phase=args[0]
    if phase=='pilot':
        source=scan('r_pilot',int(args[1]))
        paired=label('r_pilot',source,int(args[2]),8,8,'A32')
        if paired['ready']<24:raise RuntimeError('Too few native-verified R pilot roots')
        print(k_pilot(paired),flush=True)
    elif phase=='produce':
        split,worlds,count=args[1],int(args[2]),int(args[3])
        pilot=read(OUT/'r-pilot-noise.json')
        k=pilot['primary']
        source=scan(split,worlds)
        print(label(split,source,count,k,k if split=='r_offline' else 0,pilot['teacher']),flush=True)
    elif phase=='fit':
        from reveal_fit import fit
        fit(int(args[1]),int(args[2]),int(args[3]))
    elif phase=='offline':
        from reveal_fit import standalone
        standalone(int(args[1]))
    elif phase=='seal-offline':
        from reveal_fit import seal_offline
        print(seal_offline(int(args[1])),flush=True)
    else:
        raise ValueError(phase)


if __name__=='__main__':
    main(sys.argv[1:])
