"""Add candidate-specific resource schedules to a fresh copy of H2."""
from frame_build import *
def pulse(tag):
    s=corrected(tag).decode()
    s=once(s,'    if opt.get("recourse").is_some(){','''    if opt.get("pulse").is_some(){
        return pulse(root,v,step,plans,best,original,salt,opt,attempts)
    }
    if opt.get("recourse").is_some(){''')
    return s.encode()+b'\n'+(X/'pulse.rs').read_bytes()
if __name__=='__main__':make('g6',look=pulse)
