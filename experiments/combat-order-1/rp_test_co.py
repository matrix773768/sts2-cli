"""Exercise coverage, label reconstruction and estimation on pilot only, prior to final panels."""
from rp_report_co import *
import rp_report_co as report
from coverage_co import stage
def main():
    safe()
    report.csvout=lambda n,rows:None
    report.emit=lambda n,rows:None
    a=review('pilot',[])
    data=obj(Z/'pilot/audit.json.gz')
    db={(r['seed'],r['room']):{v['name']:compact(v) for v in r['answers']} for r in data['rows']}
    curve=aggregate(db,variants('pilot'),TRAIN[:1]);assert len(curve)==51
    estimates=contrast(db,'ALL96-W96',TRAIN[:1])
    assert estimates['n']==24
    t,d=stage('pilot');print(t,len(d),flush=True)
    print(put(Z/'unit.json',dict(review=a,curve=len(curve),checks=t,coverage=d,entries=estimates['n'])))
if __name__=='__main__':main()
