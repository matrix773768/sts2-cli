"""Two existing powers are fully available before and after the drink."""
from build1 import replace as patch
def engine(files,local):
    v=patch(files['generation.rs'],'fn acid_lock(s:State,c:Card)->bool{','''fn acid_lock(g:&Game,s:State,c:Card)->bool{
    if g.enemy==121 && matches!(c.kind,37|101){return false}''')
    files['generation.rs']=v
    files['listeners.rs']=patch(files['listeners.rs'],'acid_lock(s,c)','acid_lock(g,s,c)')
    files['menu.rs']=patch(files['menu.rs'],'acid_lock(s,g.cards','acid_lock(g,s,g.cards')
