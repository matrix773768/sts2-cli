"""Draw the development cost curves using the same Cartesian plotting helper as REP-12B."""

import sys

from contract import HERE, OUT, read

sys.path.insert(0, str(HERE.parent / 'ComboNight'))
from figures import plot, renderSVG
from reportlab.graphics.shapes import Drawing, Group


def chart(panel, title, field, xlabel):
    arms=panel['arms']

    def values(labels):
        data=[]
        for label in labels:
            if label not in arms:continue
            arm=arms[label]
            if field=='cpu':
                if arm['costs']['prior_shards']:continue
                cost=arm['costs']['cpu']/panel['battles']
            else:cost=arm['transitions_per_battle']
            data.append((cost,arm['groups']['all']['hp']))
        return data

    groups=[('A32',('A32',)),('K1',('K',)),('J 24/40/64',('J24','J40','J64')),
            ('R 24/40/64',('R24','R40','R64')),('Open 48/64/96',('O48','O64','O96'))]
    series=[(name,points) for name,labels in groups if (points:=values(labels))]
    drawing=plot(title,xlabel,'Mean settlement HP',series,True)
    return drawing


def figure():
    cards=[]
    for key,label in [('developer','Reused development worlds'),('supplement','New development worlds')]:
        path=OUT/(key+'-expanded.json')
        panel=read(path if path.exists() else OUT/(key+'.json'))
        for axis,xlabel in [('native','Native transitions per battle'),('cpu','CPU seconds per battle (includes replay)')]:
            cards.append(chart(panel,label,axis,xlabel))
    final=Drawing(1260,640)
    for i,drawing in enumerate(cards):
        g=Group(*drawing.contents)
        g.translate((i%2)*630,(1-i//2)*320)
        final.add(g)
    renderSVG.drawToFile(final,str(OUT/'search-cost.svg'))


if __name__=='__main__':
    figure()
