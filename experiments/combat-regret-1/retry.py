"""Only restore the display helper missing from the locked historical table writer."""
import bridge
from measure import hp
bridge.hp=hp
if __name__=='__main__':bridge.historical()
