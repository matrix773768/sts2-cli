"""Witness isolation, real public quotation traces and paired public perturbations."""
from runtime12 import *
import copy
def run():
    guard()
    db=read(old.H/'index.json')
    data=[(r,a.entry(r))for r in old.records('dev')]
    init(['B12'])
    net.torch.manual_seed(120)
    from witness12 import Decoder
    decoder=Decoder(24)
    decoder.load_state_dict(net.torch.load(W/'models/KB_120_full/w.pt',weights_only=True))
    decoder.register_forward_hook(lambda *x:(_ for _ in ()).throw(AssertionError('W in live quotes')))
    bundle=dict(W=decoder,C=ev.load());stripped=ev.load()
    saved=[];counter=Counter()
    with closing(connect())as host:
        for i,(r,b)in enumerate(data):
            configs=['disabled','randomized','stripped']if i<4 else ['stripped']
            versions=[]
            for which in configs:
                if which=='randomized':
                    for x in decoder.parameters():x.data.normal_()
                m=stripped if which=='stripped'else bundle['C']
                eng=net.Quotes(m)
                a.engines['KB']=eng
                a.start('KB');audit=[];eng.audit=audit
                x=host.run(b,cfg('B12'))
                state=x['world']
                addresses=[[depth,[hashboard(b0)for b0 in bs],vals]for depth,bs,vals in audit]
                versions.append(dict(tape=state['tape'],stages=copy.deepcopy(a.details),addr=addresses,cache=sig(sorted(hashlib.sha256(k[1]).hexdigest()for k in eng.memo))))
                if i<4:
                    # Public first trials are functions of the observed entrance, not the physical deck order.
                    for key in (1230000000000000+i,1240000000000000+i):
                        a.start('KB');side=[];eng.audit=side
                        y=host.run(b,cfg('B12'),dict(audit_force=[],resalt_at=0,resalt_key=key))
                        if not a.details or a.details[0]['step']!=0 or not side:continue
                        view=[y['world']['audit_root_public'],a.details[0],side[0]]
                        if key<1240000000000000:reference=view
                        else:
                            assert reference==view
                            counter['swaps']+=1
            assert all(z==versions[0]for z in versions)
            counter['variants']+=len(versions)
            saved.append(dict(r=r,record=versions[-1],checks=list(map(sig,versions))))
            if i%10==0:print(i,counter,flush=True);guard(False)
        assert not host.identity()['denied']
    save(W/'trace/uses.gz',dict(records=saved,counter=counter))
if __name__=='__main__':run()
