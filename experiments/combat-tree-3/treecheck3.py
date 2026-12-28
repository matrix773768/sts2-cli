"""Read-only example, optionally run the original J-B model on all live leaves."""
from env3 import *
import backup3
def clear(t,cards):
    if t['kind']=='c':
        row=cards[t['idx']]
        assert row['board']['hp']==t['hp']
        return dict(kind='public_c',row=row)
    if t['kind']=='terminal':return t
    if t['kind']=='decision':
        return dict(kind='decision',actions=[[a,clear(x,cards)] for a,x in t['actions']])
    assert t['kind']=='chance'
    return dict(kind='chance',outcomes=[[n,d,k,clear(x,cards)]for n,d,k,x in t['outcomes']])
def run(live):
    z=get(DOC/'TREE.json.gz')
    result=backup3.solve(z['tree'],z['mode'])
    assert result==z['expected']
    for j,x in z['tree']['actions']:
        print(j,z['tree']['menu'][int(j)]['path'],float(backup3.price(x)[0]))
    print('archived',result)
    if live:
        import bridge3
        pins()
        fresh=bridge3.request(dict(id=z['id'],mode=z['mode'],tree=clear(z['tree'],z['cards'])),bridge3.Teacher(ROOT,ASSET))
        assert fresh['action']==result['action'] and abs(fresh['settled']-result['settled'])<1.e-4
        print('live',fresh)
if __name__=='__main__':run('--live'in sys.argv)
