from buildwave import *
def duel(v):
    x=v['math12.rs']
    x=once(x,'    self.transport_ss(index);','''    if self.pool12.is_some()&&opt_d("SS1_DUEL",0)>0{
        self.challenge_ss(index,opt_d("SS1_DUEL",0));return
    }
    self.transport_ss(index);''')
    x=once(x,'pub(super) fn execute(){',(HOME/'duel.rs').read_text('utf8')+'\npub(super) fn execute(){')
    v['math12.rs']=x
    return v
if __name__=='__main__':build(sys.argv[1],duel(wave(patch(source()))))
