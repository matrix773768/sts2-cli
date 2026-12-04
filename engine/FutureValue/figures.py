"""Draw the paired learning curves from the archived metrics using ReportLab."""

import importlib.util

from reportlab.graphics import renderSVG

from fv_contract import HERE, OUT, read


def main():
    path=HERE.parent/'ComboNight'/'figures.py'
    spec=importlib.util.spec_from_file_location('rep12f_standard_plot',path)
    library=importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0,str(path.parent))
    try:
        spec.loader.exec_module(library)
    finally:
        sys.path.pop(0)
    for scale in (4096,16384,65536):
        path=OUT/f'train-{scale}.json'
        if not path.exists():continue
        history=read(path)['history']
        if not history:continue
        curves=[('A frozen',[(row['step'],row['dev']['A']['rmse']) for row in history])]
        curves.extend((arm+' development',[(row['step'],row['dev'][arm]['rmse']) for row in history])
                      for arm in ('B','C'))
        dev=library.plot(f'{scale:,} training battles','Paired optimizer updates','Development HP RMSE',curves,
                         marker=len(history)<6)
        renderSVG.drawToFile(dev, str(OUT/f'curve-{scale}.svg'))
        if scale==65536:
            fitted=[row for row in history if 'train_rmse' in row]
            train=[(arm+' training', [(r['step'],r['train_rmse'][arm]) for r in fitted]) for arm in ('B','C')]
            graph=library.plot('Training and development','Paired optimizer updates','HP RMSE',curves+train)
            renderSVG.drawToFile(graph, str(OUT/'curve-training-and-dev.svg'))


if __name__=='__main__':
    main()
