"""Engineer fixed baseline and tabulate independent opportunities on natural held-out histories."""
from contrast2 import *
from arena2 import index
def register():
 t=historic()
 h=table(t[3584:])
 z=Counter((x['a'],x['base']==fixed(x,h))for u in t[:3584]for x in u['offers'])
 print(z)
 index('constant','hist',0,960,'F',rule='fixed',acts=[1,2],prefs=h,trained=[3584,11776],note='Phase + identity + actual level. Fallback to same-name unupgraded then zero. Ties at zero skip, else earliest.')
if __name__=='__main__':
 with job():register()
