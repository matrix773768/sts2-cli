"""Use only an opening that visibly identifies the active Pendulum phase."""
from widegate import *
def clocked(probe,request):
    import memory8
    f,=probe(**request,history=True)
    h=f.pop('history');revs=f.pop('revivals')
    b=f['board'];rel=set(dict(b['relics']))
    assert 'LizardTail'not in rel
    facts,errs=memory8.derive(rel,h,f['pet'])
    if errs:
        # The last combat can end following EndTurn, with or without
        # rolling into an unseen new turn. This binder resolves only
        # the extra-draw case. No other first-turn draw sources.
        assert errs==['pendulum.final-end']
        assert rel=={'BurningBlood','Gorget','GoldenPearl','Pocketwatch','AmethystAubergine','Pendulum'}
        assert len(b['hand'])==6 and b['turn']==1 and facts['prior_turns']%3==2
        assert len(f['deck'])>=11 and not b['choice'] and not b['discard'] and not b['exhaust']
        assert not any(c['kind'] in ('DramaticEntrance','DramaticEntranceCard')for c in f['deck'])
    return dict(f,**facts)
def run(tag='w3',dst='clock54',arms='Leaf Tree Rotate Long'):
    readyj()
    import match8
    old=match8.open_live
    try:
        match8.open_live=clocked
        rerun(tag,dst,['47_6'],entry,arms,script='fullclock')
    finally:match8.open_live=old
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
