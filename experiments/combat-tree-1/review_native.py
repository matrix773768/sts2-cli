"""Translate the W15 tag only at the cold SOLVE-8 decoder boundary.
In SOLVE-8, W denoted the old solved-by-proof arm. In TREE-1 it is
a normal, fully logged math policy with a Full fingerprint, like M/A/C.
"""
from physical import *
if __name__=='__main__':
    t=base()
    cold=t.b.replay
    def decoder(reader,r,x,z):
        if z['arm']=='W':
            assert NATIVE['W']=='W15' and z['full']['fingerprint'] and 'proof' not in z
            z=dict(z,arm='W15')
        return cold(reader,r,x,z)
    t.b.replay=decoder
    review('native')
