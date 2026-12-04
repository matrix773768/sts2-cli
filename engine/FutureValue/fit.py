"""Train a common-seed pair at a verified natural-battle inventory size."""

import sys

from fv_learning import fit


if __name__=='__main__':
    fit(int(sys.argv[1]))
