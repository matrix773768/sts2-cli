"""Render static evidence figures and export per-update diagnostics from the sealed ledger."""
import csv
import json
import statistics
from pathlib import Path
from xml.sax.saxutils import escape

HERE=Path(__file__).resolve().parent
NIGHT=HERE.parents[2]/'fw2-work/night-B'
COLORS=['#126592','#ac4a24','#29745d']
MARKS=[5.037164,10.001857,20.001178,24.939362]


def readcsv(name):
    with (HERE/name).open() as f:
        return [{k:float(v) if v else None for k,v in r.items()} for r in csv.DictReader(f)]


def render(filename,title,subtitle,panels):
    w,h=1100,100+len(panels)*168
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
           '<rect width="100%" height="100%" fill="#fff"/>']
    def label(x,y,s,size,color='#253441'):
        lines.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}">{escape(s)}</text>')
    label(52,33,title,24);label(52,59,subtitle,15)
    for i,(heading,data,keys,cap) in enumerate(panels):
        y=83+i*168
        label(58,y+14,heading,16)
        for j,(k,name) in enumerate(keys):
            label(533+j*172,y+14,name,14,COLORS[j])
        x0,x1,y0,y1=75,1050,y+30,y+130
        def x(r):return x0+(x1-x0)*r['total']/25e6
        def val(v):return y1-(y1-y0)*v/cap
        for v in [0,cap/2,cap]:
            p=val(v)
            lines.append(f'<path d="M{x0} {p} H{x1}" stroke="#dae0e3"/>')
            label(14,p+4,f'{v:.3g}',13)
        for n in MARKS:
            p=x0+(x1-x0)*n/25
            lines.append(f'<path d="M{p} {y0} V{y1}" stroke="#afbcc3" stroke-dasharray="4 4"/>')
        for j,(k,_) in enumerate(keys):
            group=[]
            def flush():
                if len(group)>1:
                    lines.append(f'<polyline fill="none" stroke="{COLORS[j]}" stroke-width="1.65" points="{" ".join(group)}"/>')
                elif group:
                    a,b=group[0].split(',')
                    lines.append(f'<circle cx="{a}" cy="{b}" r="2" fill="{COLORS[j]}"/>')
                group.clear()
            for r in data:
                if r[k] is None:flush()
                else:group.append(f'{x(r):.2f},{val(r[k]):.2f}')
            flush()
        for n in (0,5,10,15,20,25):
            label(x0+(x1-x0)*n/25-5,y1+20,str(n),13)
    label(410,h-8,'Cumulative effective decisions (millions)',16)
    (HERE/filename).write_text('\n'.join(lines+['</svg>']),encoding='utf8')


def main():
    for file,name,title in [('fixed-dev.csv','fixed-dev.svg','Fixed greedy development panel'),
                            ('train-A.csv','train-A.svg','On-policy fresh starts (A only)')]:
        d=readcsv(file)
        unit='96 attempts per evaluation' if file.startswith('fixed') else 'attempt-weighted bins between successive dev evaluations'
        render(name,title,unit+'   |   Dashed lines: handoff and saved checkpoints. Missing boss encounters leave gaps.',[
            ('Full-run win fraction',d,[('win_rate','Victory')],max(.012,max(r['win_rate'] for r in d)*1.05)),
            ('Act reach fraction',d,[('act2','Act 2'),('act3','Act 3')],1),
            ('Conditional boss pass fraction',d,[(f'boss{i}_rate',f'Act {i}') for i in (1,2,3)],1),
            ('Mean floor reached',d,[('mean_floor','Floor')],30),
            ('Outcome fractions',d,[('death','Death'),('truncated','Truncated'),('other','Unresolved / other')],1)])
    c=json.loads((NIGHT/'curve.json').read_bytes())
    keys=['value_mse','entropy','grad_norm','approx_kl','loss','parity']
    with (HERE/'optimizer.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['update','total',*keys])
        writer.writeheader()
        for u in c:writer.writerow({k:u[k] for k in writer.fieldnames})
    smooth=[]
    for i in range(0,len(c),40):
        batch=c[i:i+40]
        smooth.append(dict(total=batch[-1]['total'],**{k:statistics.mean(u[k] for u in batch) for k in keys}))
    t=readcsv('throughput.csv')
    for r in t:r['acceptance']=r['effective']/r['actions']
    panels=[(label,smooth,[(k,label)],max(r[k] for r in smooth)*1.05) for k,label in
            [('value_mse','Value MSE'),('entropy','Policy entropy'),('approx_kl','Approximate KL'),('grad_norm','Gradient norm before clipping')]]
    panels.extend([('Overnight effective decisions per second',t,[('effective_per_s','Throughput')],max(r['effective_per_s'] for r in t)*1.02),
                   ('Overnight effective / executed training actions',t,[('acceptance','Acceptance fraction')],1)])
    render('diagnostics.svg','Optimizer and production','Optimizer: unweighted means over 40 updates. Production: adjacent wall-clock ledger marks.',panels)


if __name__=='__main__':main()
