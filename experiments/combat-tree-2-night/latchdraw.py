"""Use a single pressure decision for comparable root actions. Reset per quote."""
from tnenv import *
from build1 import replace as patch
def apply(v):
    v=patch(v,'wave_size:usize,proofs:Proofs2,','front_pressure:bool,wave_size:usize,proofs:Proofs2,')
    v=patch(v,'wave_size:0,proofs:Proofs2::','front_pressure:false,wave_size:0,proofs:Proofs2::')
    v=patch(v,'self.cfg.study&113==0','self.cfg.study&241==0')
    k='if self.cfg.study&64!=0 && self.z.attempt>1{return false}'
    v=patch(v,k,k+'''
                // A one-edge intervention leaves rival prices stale.
                // Switch only when the first law is forecast to consume at
                // least half the quote budget in a forced second deal.
                // Never look ahead at whether it actually rolled back.
                if self.cfg.study&128!=0 && self.z.attempt>1 && !self.front_pressure{return false}''')
    k='if cost<self.stop/2{return false}'
    v=patch(v,k,k+'''
                if self.cfg.study&128!=0 && self.z.attempt==1{self.front_pressure=true}''')
    return v
