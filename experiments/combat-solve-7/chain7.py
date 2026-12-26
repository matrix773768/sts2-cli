from wire7 import *
def chain(tag):
    pins();out=[]
    with worker7(tag)as u:
        for row in read(Z/'survey.gz')['out']:
            f,*nexts=row['frames'];g=Game7(f);s=g.init;records=[]
            for idx,nf in zip(row['tape'],nexts,strict=True):
                aa=compare7(g,s,u,f);act=next(a for a in aa if aa[a]==idx)
                new,c,w,d=edge7(g,s,act,u,f['board']['hp'],nf)
                if new:compare7(g,new,u,nf)
                records.append((act,c,w,d));s=new;f=nf
            print(records);out.append(records)
    save(f'chain/{tag}.json',out)
if __name__=='__main__':chain(sys.argv[1])
