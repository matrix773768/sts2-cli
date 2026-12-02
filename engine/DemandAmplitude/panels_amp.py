"""Reuse the 2A natural screen with a disjoint donor range and a new asset namespace."""
from amplitude import *
import panels2

def main():
    excluded=panels2.exclusions()|set(js(PREV/"screen.json")["donors"])
    panels2.exclusions=lambda:excluded
    panels2.START=3793000000;panels2.TARGET=TARGET;panels2.OUT=OUT
    panels2.confirmation()
    dev=gz(PREV/"dev.json.gz");zipout(OUT/"dev.json.gz",dev)
    assert not {s["world"] for s in dev}&{s["world"] for s in gz(OUT/"confirm.json.gz")}
if __name__=="__main__":main()
