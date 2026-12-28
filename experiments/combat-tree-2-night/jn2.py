"""Restricted ordinary Jackpot. No fifth target or high slot unresolved queue."""
from build1 import replace as patch
def engine(files,local):
    files['api.rs']=patch(files['api.rs'],'self.enemy,123|127|203','self.enemy,4|18|107|108|111|112|124|123|127|203')
