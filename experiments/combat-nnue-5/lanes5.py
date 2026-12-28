# Independent path even if two Windows clocks return the same tick.
from env5 import *
import origins5,acquire
from contextlib import contextmanager
human=acquire.human
@contextmanager
def distinct():
    acquire.OUT=OUT/f'lane-{sys.argv[1]}-{os.getpid()}'
    with human() as x:yield x
acquire.human=distinct
origins5.collect(*map(int,sys.argv[1:]))
