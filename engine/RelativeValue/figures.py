"""Development metric figures using the same ReportLab plot as the earlier REP studies."""

import importlib.util
import sys

from reportlab.graphics import renderSVG

from rg_contract import HERE, OUT, read


def main():
    source=HERE.parent/'ComboNight'/'figures.py'
    spec=importlib.util.spec_from_file_location('rep12g_plot',source)
    library=importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(source.parent))
    try:spec.loader.exec_module(library)
    finally:sys.path.pop(0)
    for tag in ('main','repeat','zero'):
        path=OUT/f'fit-{tag}.json'
        if not path.exists():continue
        fit=read(path)
        for title,name,key in (
            ('Development value difference','gap','gap_rmse'),
            ('Development observed choice regret','regret','regret'),
            ('Development natural C prediction','natural','rmse'),
        ):
            domain='natural' if name=='natural' else 'menu'
            pairs=[(a,[(x['step'],x['dev'][a][domain][key]) for x in fit['history']])
                   for a in ('B0','B1','C0','C1') if a in fit['selected']]
            graphic=library.plot(title,'Paired optimizer updates','HP',pairs,marker=True)
            renderSVG.drawToFile(graphic,str(OUT/f'{tag}-{name}.svg'))


if __name__=='__main__':
    main()
