"""Paired development configurations. No policy input outside the public game."""
from match8 import *
FIELDS='word length roots best rnode redge nodes edges hits fast discarded trunc barrier deal generated slow rows forced trials dead open closed future steps peak cache'.split()
OPTIONS='word length cost score used n total squares failed'.split()
BUDGET={'r':(56,256,180,107,212),'o':(56,256,180,107,192),'p':(56,256,180,107,202),'m':(56,256,180,107,172),'n':(56,256,180,107,182),'k':(56,256,180,107,152),'l':(56,256,180,107,162),'i':(40,256,180,107,132),'j':(56,256,180,107,142),'g':(96,256,180,107,112),'h':(40,256,180,107,122),'e':(40,256,180,107,92),'f':(40,256,180,107,102),'c':(40,256,180,107,72),'d':(40,256,180,107,82),'a':(40,256,180,107,36),'b':(40,256,180,107,37),'M':(18,40,96,107,42),'O':(18,40,96,107,52),'S':(18,40,96,107,62),'Q':(40,256,180,107,12),'N':(40,256,180,107,22),'T':(40,256,180,107,32),
        'U':(40,256,180,9001,32),'F':(40,256,180,9001,22),'G':(18,40,96,9001,2),'R':(40,256,180,107,2),'X':(18,40,96,107,2),'Y':(18,40,96,107,3),'Z':(18,40,96,107,4),'V':(18,40,96,107,5),'C':(18,40,96,107,1),'K':(28,96,144,107,1),'B':(12,12,48,107),'D':(1,1,48,107),'H':(18,40,96,107),'J':(8,6,32,107)}
def decode(row):
    word=row.pop('word');n=row.pop('length')
    row['path']=list(word.to_bytes(n,'little'))
    return row
def quote(g,s,u,arm,index):
    if arm=='A':return quote0(g,s,u,arm,index)
    args=BUDGET[arm]
    at=NS()
    fields=list(map(int,u.call(g,'dispatch',s,*args)))
    took=NS()-at
    n=len(FIELDS)
    head=decode(dict(zip(FIELDS,fields[:n],strict=True)))
    extra=(3 if len(args)>=5 and args[4]>=40 else 0)+(8 if args[-1]in (72,82,92,102,172,182,192,202,212)else 0)
    if len(fields)==n+extra+3+len(OPTIONS)*head['roots']:
        head['laws']=fields[n:n+3]
        n+=3
    if len(args)>=5 and args[4]>=40:
        head['inner'],head['inner_open'],head['advanced']=fields[n:n+3]
        n+=3
    if args[-1]in (72,82,92,102,172,182,192,202,212):
        head['replay']=dict(zip('initial compare visits states share changed applied covered'.split(),fields[n:n+8],strict=True))
        n+=8
    k=len(OPTIONS)
    assert len(fields)==n+k*head['roots']
    candidates=[decode(dict(zip(OPTIONS,fields[off:off+k],strict=True)))for off in range(n,len(fields),k)]
    assert head['path']==candidates[head['best']]['path']
    assert head['trials']==head['closed']+head['open']==sum(v['n']for v in candidates)
    return dict(head,args=args,ns=took,choices=candidates),[]
if __name__=='__main__':run(*sys.argv[1:],choose=quote)
