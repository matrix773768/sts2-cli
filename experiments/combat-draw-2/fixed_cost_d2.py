"""Post-lock diagnostic. Re-time only the frozen equal-work control, no new search settings."""
from meter_d2 import clocks
from freeze_d2 import lock,ARM,TAG
if __name__=='__main__':
    lock()
    clocks('confirm',TAG,{'b':(0,100,'H'),'fixed':(ARM,100,'H')},{'H':24},2,'FIXED_CLOCK')
