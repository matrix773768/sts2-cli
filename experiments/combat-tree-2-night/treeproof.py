"""Drive the independent file reader and fault injection without any search service."""
from tnenv import *
import puretree
def proof(prefix='initial'):
    names=['dev','old']if prefix=='initial'else['new']
    data=[]
    for f in sorted((OUT/'cold/raw').glob('*.gz')):
        if f.stem.split('-')[0]not in names:continue
        t=get(f);q=puretree.inspect(t);z=t['data']
        data.append(dict(key=t['key'],label=t['label'],build=t['build'],gold=int(t['reference']),**q))
        print(f.stem,q['transactions'],q['checks'],q['actions'],q['atoms'],flush=True)
    assert data
    table('TREE-COLD-'+prefix.upper()+'.csv',data)
    save('cold/graphs-'+prefix+'.json',dict(n=len(data),reader=pin(HOME/'puretree.py'),count=sum(q['checks']for q in data)))
def corrupt():
    r=get('cold/raw/dev-30210.gz');v=r['data']
    puretree.inspect(r)
    tests=[]
    for k,i,j in [('O',0,4),('O',0,19),('F',0,4),('N',1,4),('P',1,8),('H',0,2),('L',0,2),('U',4,10),('M',0,64)]:
        old=v[k][i][j];v[k][i][j]=0 if k=='O'and j==19 else old+10**6
        try:puretree.inspect(r)
        except (AssertionError,ValueError,IndexError):tests.append([k,i,j])
        else:raise AssertionError((k,i,j))
        finally:v[k][i][j]=old
    print('tamper rejected',tests)
    save('cold/rejected.json',tests)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
