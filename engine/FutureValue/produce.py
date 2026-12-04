"""Entry point for immutable-history sidecar extraction."""

import argparse

from fv_data import main


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('task',choices=['gate','train','dev','confirm'])
    parser.add_argument('limit',nargs='?',type=int)
    args=parser.parse_args()
    main(args.task,args.limit)
