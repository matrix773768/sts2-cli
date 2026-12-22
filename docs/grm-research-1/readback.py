"""Exercise the portable non-mutating verification functions after the sole score release."""
from lab import *
from verify_release import examples,local_recount,regenerate,recount
if __name__=='__main__':
    assert Path('revealed.json').exists()
    assert protected()==js('base.json')['base']
    with job('offline-validation'):
        h=fh('verify_release.py')
        state('checking release','all','rebuild exact locked fixture and replay actions on CPU',280)
        values=dict(verifier=h,copy=fh('rebuild_fixture.py'),examples=examples(X),scores=local_recount(X),roots=regenerate(X,D))
        print('fixture',values,flush=True)
        values['rows']=recount(X,D)
        assert values['rows']==js('revealed.json')['verified']
        print(put('readback.json',values))
        state('reporting','all','offline replay verified, no new runs',None)
