"""Fixed aliases. No access to entries, actions, labels, results or reference policies."""
import re
NAMES=dict(Fast='Pack_384_control_U_0_{s}_6',Extra='Pack_384_control_U_0_{s}_12',
    Plan='G_full_mix_2_3_{s}',Uniform='G_uniform_mix_2_3_{s}',Gap='G_gap_mix_2_3_{s}',
    More='G_uniform_more_2_3_{s}',Blind='G_blind_mix_2_3_{s}')
def expand(name):
    match=re.fullmatch(r'([A-Za-z]+)([1-4]?)',name)
    if not match or match[1] not in NAMES:raise ValueError(name)
    return NAMES[match[1]].format(s=match[2]or'0')
def resolve(name):
    from adaptive7 import config
    return config(expand(name))
