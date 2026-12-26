from freeze_ss import *
def run(task):
    rows=locked()
    assert task in ('run','reverse','cost','repeat')
    data=actual(rows);lab=Host()
    try:
        for j,r in enumerate(rows):
            k=r['rank'];x=data[r['entry']]
            file=f'{task}/{k}.gz'
            if (Zss/file).exists():continue
            assert classify(x['f'])==tuple(r[t] for t in ('remaining','checked','added'))
            reports={}
            seq=['U','D'] if j%2==0 else ['D','U']
            if task=='reverse':seq.reverse()
            if task=='run'and r['wide']:seq.append('adapter')
            if task=='cost':
                if k not in ('4138','12690','24010','7226','16634'):continue
                seq=['wide','strata','both']
            if task=='repeat':
                if j>=40:continue
                seq=['checked']
            for tag in seq:
                mode=0 if tag=='U'else 2 if tag=='checked'else 1
                u=Dual('start'if tag=='adapter'else'final')
                width=10 if tag in ('wide','both')else 4
                picks=9 if tag in ('strata','both')else 3
                try:z=record(lab,u,r,x,mode,Game if tag=='adapter'else Extended,width,picks)
                finally:
                    if u.p.poll()is None:u.close()
                if 'error'in z or task=='cost':show(z)
                reports[tag]=z
            putss(file,reports)
            if task in ('run','reverse'):
                if not any('error'in reports[q]for q in 'UD'):
                    assert signature_ss(reports['U'])==signature_ss(reports['D'])
                    if task=='reverse':assert signature_ss(reports['D'])==signature_ss(read(Zss/f'run/{k}.gz')['D'])
            if j%10==9 or j==55:print(task,j+1,k)
    finally:lab.close()
if __name__=='__main__':run(sys.argv[1])
