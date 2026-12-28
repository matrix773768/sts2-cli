"""One fixed set of singleton prints and three split prints for the Forge."""
from tnenv import *
from build1 import replace as patch
def engine(files,local):
    files['effects.rs']+='\n'+local('forge')
    k='42 => forge(g, s, 0, true),'
    files['items.rs']=patch(files['items.rs'],k,'42 => { forge(g, s, 0, true); mask_forge(g,s) },')
    k='    if pair_domain(s){return pair_view(g,s).map(Some)}'
    files['generation.rs']=patch(files['generation.rs'],k+'',k+'\n    if let Some(v)=mask_view(g,s){return Ok(Some(v))}')
