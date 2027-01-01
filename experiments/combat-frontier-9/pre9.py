"""Reconstruct the four diagnostic fights before the timing control was sized."""
import arena_f9 as a
if __name__=='__main__':
    a.MODES[-1]='Extra'
    a.run('warm2','pilot','0')
