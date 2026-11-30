"""Evaluate equal-time endpoints on the development worlds and record model identities."""
from run import *
def main():
    for arm in ('A','B'):
        out=HERE/arm; result={}
        for role in ('latest','best'):
            p=out/(role+'.pt'); model,_,cp=init(p)
            runner=Runner(ENGINE,WORK/('dev-final-'+arm),3);model.export(runner.weights)
            rows,_=runner.collect(runjobs(84700000,96,'greedy'))
            result[role]=dict(metrics=summarize(rows),sha256=digest(p),total=cp['state']['total'],update=cp['state']['update'])
        def rank(role):
            m=result[role]['metrics']
            return (m['victories'],m['reaches'][1],m['reaches'][0],m['mean_floor'])
        chosen='latest' if rank('latest')>rank('best') else 'best'
        result['selected']=dict(file=chosen+'.pt',update=result[chosen]['update'],sha256=result[chosen]['sha256'])
        write(out/'dev-final.json',result)
if __name__=='__main__':main()
