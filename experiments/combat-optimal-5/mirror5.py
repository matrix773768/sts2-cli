"""Test every hit count between the two native gold anchors, both levels."""
from threshold5 import *
if __name__=='__main__':
    setup()
    level,hits=map(int,sys.argv[1:])
    assert level in (0,1) and 4<=hits<=9
    case('duo',level,(10 if level else 20)*hits,16)
