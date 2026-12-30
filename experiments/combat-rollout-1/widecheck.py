from pilotro import *
def run(lane,total):
    check()
    with environment(),closing(Client('broad'))as host:
        for group,d in [('dev',180),('hard',220)]:
            for i,r in enumerate(roots(group)):
                if i%int(total)!=int(lane):continue
                out='wide/'+r['key']+'.gz'
                if (OUT/out).exists():continue
                x=fixed(host,r,pairs(r),24,2,d,i)
                save(out,orjson.dumps(dict(r=r,sample=x)))
if __name__=='__main__':
    if sys.argv[1]=='run':lanes(3,'part')
    else:run(*sys.argv[2:])
