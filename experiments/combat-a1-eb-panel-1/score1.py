"""Read-only reference summaries using the unchanged kit library. Validate values, not slot keys."""
from pair1 import *
def reference_summary(manifest,reference,quota=None):
    pin=digest(manifest)
    check(pin==read(DOC/'PANEL.json')['manifest'],'wrong manifest')
    m=read(manifest)
    a=score.score_subset(table(reference),m,pin,quota)
    check(all(row['arm']=='P'for row in a.values()),'reference must be P')
    return dict(score.summary(a),panel=pin,quota=quota or m['quota'])
if __name__=='__main__':
    kit()
    cli=argparse.ArgumentParser()
    cli.add_argument('manifest',type=Path)
    cli.add_argument('reference',type=Path)
    cli.add_argument('--quota',type=int,choices=panel.TIERS)
    args=cli.parse_args()
    print(json.dumps(reference_summary(args.manifest,args.reference,args.quota),allow_nan=False,indent=2))
