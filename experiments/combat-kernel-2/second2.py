"""Recheck the order-reversed comparison with the identical frozen tree verifier."""
import bcold2
from reader2 import K,save
def redirect(f,results):
    assert f==K/'treecheck.json'
    return save(K/'treecheck2.json',results)
if __name__=='__main__':
    bcold2.save=redirect
    bcold2.verify_trees('bh2','bc2')
