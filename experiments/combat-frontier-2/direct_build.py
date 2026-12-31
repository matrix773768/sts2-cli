"""Direct near-hand control in an isolated native branch. Auction and samples use disjoint seeds."""
from sector_build import *
def direct_combo(s):return extend(s)+b'\n'+(E/'direct_combo.rs').read_bytes()
def direct(tag):
    text=generate(tag).decode()
    text=once(text,'    if opt.get("second").is_some(){','''    if opt.get("direct").is_some(){
        return third(root,v,step,plans,best,original,salt,opt,attempts)
    }
    if opt.get("second").is_some(){''')
    return text.encode()+b'\n'+(E/'direct.rs').read_bytes()
if __name__=='__main__':
    nb.overlay=host_overlay;nb.paint=direct;nb.combo=direct_combo;nb.make(sys.argv[1])
