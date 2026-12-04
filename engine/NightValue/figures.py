"""Render archived training and cost curves with ReportLab."""

import json
import sys
from pathlib import Path

from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, String
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib.colors import HexColor


def plot(archive, file, title, horizontal, vertical, series):
    drawing=Drawing(650,340)
    drawing.add(String(55,315,title,fontName='Helvetica-Bold',fontSize=15))
    drawing.add(String(55,290,vertical,fontSize=10))
    drawing.add(String(160,30,horizontal,fontSize=10))
    graph=LinePlot()
    graph.x=55;graph.y=60;graph.width=425;graph.height=215
    graph.data=[data for _,data in series]
    graph.xValueAxis.labels.fontSize=9
    graph.yValueAxis.labels.fontSize=9
    graph.yValueAxis.visibleGrid=True
    graph.yValueAxis.gridStrokeColor=HexColor('#e0e7ef')
    for i,(name,points) in enumerate(series):
        color=HexColor(('#27698c','#884694','#846816','#317b62','#a34e43','#365393')[i%6])
        style=graph.lines[i]
        style.strokeColor=color;style.strokeWidth=1.7
        marker=makeMarker('FilledCircle');marker.size=4;marker.fillColor=color;style.symbol=marker
        y=270-20*i
        drawing.add(Line(495,y,515,y,strokeColor=color,strokeWidth=2))
        drawing.add(String(520,y-3,name,fontSize=9))
        if len(points)==1:
            style.strokeWidth=0
    drawing.add(graph)
    renderSVG.drawToFile(drawing,str(archive/file))


def curves(archive):
    for kind,title,value,gap in (
        ('r','Reveal value gap','dev','HP gap RMSE'),('v','Natural C value','all','Settlement HP RMSE'),
    ):
        series=[]
        for path in sorted(archive.glob(f'{kind}-fit-*.json'),key=lambda x:int(x.stem.split('-')[-1])):
            rows=json.loads(path.read_text('utf8'))['curve']
            points=[(r['step'],r[value]['rmse'] if kind=='r' else r['dev'][value]['rmse']) for r in rows]
            trained=[(r['step'],r['train_rmse']) for r in rows if 'train_rmse' in r]
            tag=path.stem.split('-')[-1]
            series.extend(((tag+' dev',points),(tag+' train',trained)))
        if series:
            plot(archive,kind+'-learning.svg',title,'Optimizer updates',gap,series)

    for panel in ('h1','h2','preseal','hold'):
        path=archive/f'battle-{panel}.json'
        if not path.exists():continue
        arms=json.loads(path.read_text('utf8'))['arms']
        series=[(name,[(arm['clock']['cpu']/arm['strata']['all']['n'],arm['strata']['all']['hp'])])
                for name,arm in arms.items()]
        plot(archive,panel+'-cost.svg','Native replayed battles - '+panel,
             'CPU seconds per battle','Mean settlement HP',series)


if __name__=='__main__':
    curves(Path(sys.argv[1]))
