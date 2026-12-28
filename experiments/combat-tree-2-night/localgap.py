from debit import *
def test():
    v=get('finish/30210-G.gz');ix=get('compare/gapsG.json')['gaps'][0]['index']
    assert ix==1578
    z=v['body'][ix];s=tuple(z['s'])
    r=oldrows()['30210'];g=adapt(r)
    with lifted()as m,service('v5')as h,host()as u:
        q=quote2(h,r,arms()['G'],s=s)
        assert q['D'][0][:10]==z['d'][:10]
        vals={}
        for j in (0,5):
            f=q['F'][j];y=candidate(m,u,g,s,code(f),4,150000,5000000)
            print(j,y.get('lo'),y.get('up'),y.get('stop'));vals[j]=y
        assert all(y['lo']==y['up']for y in vals.values())
        assert Q(vals[5]['lo'])-Q(vals[0]['lo'])==Q(8,385)
        save('compare/gap-state.gz',dict(idx=ix,state=s,control=q,vals=vals))
if __name__=='__main__':test()
