"""Second pricing path. Original J-B weights, separate inventory per physical instance.
Checks both independent dense inputs and the reference service's deduplication."""
from env3 import *
import numpy as np
import bridge3,backup3
def separate(row,enc):
    b=bridge3.guard(row).copy()
    cards=[]
    def add(c):
        cards.append(c);return len(cards)-1
    deck=[add(c) for c in row['deck']]
    for z in ['hand','play','top','bottom','discard','exhaust']:b[z]=[add(c)for c in b[z]]
    b['bag']=[(add(c),n)for c,n in b['bag']]
    inv=enc.Inventory()
    ids=inv.board(b,deck,enc.card_table(cards))
    full=np.array(inv.table,dtype='f4')[ids]
    return full
def independent(teacher,rows):
    if not rows:return [],0
    result=[];entities=0
    for off in range(0,len(rows),47):
        group=rows[off:off+47]
        ref,indices=bridge3.project(group,teacher.enc)
        data=[separate(row,teacher.enc)for row in group]
        bank=[np.zeros(16,dtype='f4')]
        ix=np.zeros((len(group),max(map(len,data))),dtype='i4')
        for j,m in enumerate(data):
            np.testing.assert_array_equal(ref[indices[j][indices[j]>0]],m)
            ix[j,:len(m)]=np.arange(len(bank),len(bank)+len(m))
            bank.extend(m);entities+=len(m)
        y=teacher.predict(np.array(bank,dtype='f4'),ix)
        result.extend(y)
    return result,entities
def visit(tree,prices,c):
    k=tree['kind']
    if k=='c':
        idx=tree['idx'];c['c']+=1
        y=prices[idx]
        assert abs(y-tree['delta'])<0.0001
        tree['delta']=y
    elif k=='terminal':
        c['terminal']+=1
    elif k=='chance':
        c['chance']+=1
        for n,d,obs,x in tree['outcomes']:visit(x,prices,c)
    else:
        c['decision']+=1
        for i,x in tree['actions']:visit(x,prices,c)
def trees():
    for j in [7,9,21,23]:
        a=get(f'inspect2/{j}.gz')['results']['B']
        for i,q in enumerate(a['decisions']):
            if q.get('proof'):yield f'tune.{j}.{i}',q['proof']['tree'],q['proof']['cards']
    for group in ['transfer','review','weak']:
        for j in range(5):
            f=get(f'fixed/{group}/{j}.gz')
            if f.get('tree'):yield f'{group}.{j}',f['tree'],f['boards']
    for file in sorted((OUT/'case1').glob('key-*.gz')):
        row=get(file)
        yield file.stem,row['tree'],row['cards']
    for file in sorted((OUT/'depthwide').glob('*.gz'))+sorted((OUT/'case1').glob('deep-*.gz')):
        f=get(file)
        if f.get('tree'):yield 'deep.'+file.stem,f['tree'],f['boards']
def main(label):
    pins()
    teacher=bridge3.Teacher(ROOT,ASSET)
    report=[]
    for name,root,boards in trees():
        p,entities=independent(teacher,boards)
        orig=backup3.solve(root,'B')
        assert int(orig['action'])==root['take'][0]
        err=0
        for a,t in root['actions']:
            err=max(err,abs(float(backup3.price(t)[0])-root['cols'][0][int(a)]))
        assert err<1.e-9
        c=Counter()
        visit(root,p,c)
        cold=backup3.solve(root,'B')
        report.append(dict(name=name,rows=len(p),entities=entities,err=err,backup=orig,cold=cold,counts=c,
                           changed=cold['action']!=orig['action']))
        print(name,len(p),entities,round(err,11),orig['action'],cold['action'])
    print(save(f'audit/{label}.json',report))
if __name__=='__main__':main(sys.argv[1])
