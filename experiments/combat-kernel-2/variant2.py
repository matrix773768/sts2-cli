"""Second pass extends the combat-only domain to belt drops and native atomic choices."""
from host2 import *
import importlib.util
spec=importlib.util.spec_from_file_location('vproject2',HERE/'build2.py')
project=importlib.util.module_from_spec(spec);sys.modules['vproject2']=project;spec.loader.exec_module(project)
import testing2 as t
def expanded(src,profile):
    if profile:t.test_overlay(src,True)
    else:t.hot(src,False)
    f=src/'src/bin/collect.rs'
    x=project.edit(f.read_text('utf8'),'|EndTurn|CombatResolveChoice{..}){4}', '|EndTurn|CombatResolveChoice{..}|CombatResolveChoiceTakeFirst{..}|DiscardPotion{..}){4}')
    f.write_text(x,'utf8')
if __name__=='__main__':project.build(K,sys.argv[1],expanded,'--profile'in sys.argv)
