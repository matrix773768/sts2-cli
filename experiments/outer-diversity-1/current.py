"""Immutable amendment to prices. Use fixed raw coordinates and preserve every original opportunity draw."""
import sampler,audit
from diversity import *
def revised(menu,prices):
    if menu[4]==1 and (menu[0],menu[1]) in prices:
        values=prices[menu[0],menu[1]]
        assert len(values)==len(menu[5])
        for opt,price in zip(menu[5],values):opt[1]=price
    return menu
def changes():
    return {(q['id'],q['t']):q['offers'][0] for q in read(Z/'pricing.json')['checks'] if len(q['offers'])==1}
class Effective(sampler.Bank):
    def __init__(self):
        super().__init__()
        self.prices=changes()
    def get(self,offset):
        return revised(super().get(offset),self.prices)
class Independent(audit.Reader):
    def __init__(self):
        super().__init__()
        self.prices=changes()
    def menu(self,n):
        row=super().menu(n)
        if (row[0],row[1]) in self.prices:
            for j,cost in enumerate(self.prices[row[0],row[1]]):row[5][j][1]=cost
        return row
