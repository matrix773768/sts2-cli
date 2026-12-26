"""Self-check receipt arithmetic and metadata-only differences on synthetic rows."""
def compare(start,end,bills,overhead):
    assert overhead>=0 and start
    assert len(bills)==len(dict(bills))
    expected=dict(bills);value=0
    for name,p in start.items():
        y=end.get(name)
        if p==y:assert name not in expected;continue
        assert not p[2] and expected.pop(name)==(p,y)
        if y is not None:assert y[0]==p[0] and not y[2] and y[1]<p[1]
        value+=p[1]-(y[1]if y else 0)
    assert not expected and not end.keys()-start.keys()
    assert sum(x[1]for x in start.values())-sum(x[1]for x in end.values())==value
    return value-overhead
def test():
    a=(1,900,False);b=(2,400,False);c=(3,10,True);y=(2,260,False)
    start={'old':a,'plain':b,'fixed':c};end={'plain':y,'fixed':c}
    bills=[('old',(a,None)),('plain',(b,y))]
    assert compare(start,end,bills,40)==1000
    failures=[(end,bills[:1]),(end,bills+bills),(dict(end,extra=a),bills),
        (dict(end,plain=(9,260,False)),bills),({'plain':y},bills+[('fixed',(c,None))]),
        (start,bills),(dict(end,fixed=(3,11,True)),bills)]
    for actual,receipts in failures:
        try:compare(start,actual,receipts,40)
        except (AssertionError,KeyError):continue
        raise ValueError('not rejected')
    print('passed',1,len(failures))
if __name__=='__main__':test()
