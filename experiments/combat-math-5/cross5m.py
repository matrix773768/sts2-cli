from ctx5 import *
import bound5m
def main():
    s=(Z5/'build/bounds/code.rs').read_text().replace('word:0},false,b==Z','word:0},true,b==Z')
    assert 'word:0},false' not in s
    gen5('untrimmed',s)
    rows={r['name']:r for r in read(Z5/'dev.gz')+read(Z5/'new.gz')}
    data=[]
    for name,t in [('976065',6),('961382',5),('P08',5),('N01',6)]:
        r=rows[name]
        bound5m.proof(r,t)
        ref=read(Z5/f'bounds/{name}-{t}.gz')
        u=Engine5('untrimmed')
        try:
            *lines,stats=u.ask(trial4.query(r['st'],r['hp'],r['mask'],t,2)).split(b'|')
        finally:u.close()
        result={}
        for line in lines:
            word,c,l,h=map(int,line.split())
            result[trial4.show(trial4.decode(word))]=[c,l,h]
        assert result==ref['options']
        data.append(dict(name=name,t=t,n=len(result),stats=list(map(int,stats.split())),hash=sha(raw(result))))
        print(name,len(result),stats)
    put5('cross.json',data)
if __name__=='__main__':main()
