"""Single-owner policy bridge. The controller receives public observations and frozen C scores."""
from hub7 import *
import policy_f6 as policy
import menus7
class Controller(host6.Engine):
    def __init__(self,tag):
        def router(fn,**kw):
            wrapped=bind(fn,**kw)
            assert fn.__name__=='respond'
            def respond(obj,q):
                if 'frontier6'not in q:return wrapped(obj,q)
                data=q['frontier6']
                c=self.opts;kind=c.get('design')
                assert c['mode']>0
                if data['type']=='menu':
                    if kind is None:self.current=policy.menu(data,c)
                    elif kind=='D':self.current=menus7.compose(data,c,obj.planned)
                    else:
                        from adaptive7 import Session
                        self.session=Session(data,c,obj.planned,self.engine.lanes[self.pricer])
                        self.current=self.session.offer
                    return self.current
                if data['type']=='price':
                    result=policy.value(data,self.current,self.engine.lanes[self.pricer],c)
                    self.current=None
                    return result
                assert data['type']=='step7'
                return self.session.update(data)
            return respond
        host5.bind=router
        self.session=None
        host5.Host.__init__(self,{'pilot7':'cold1','pilotB':'beta'}.get(tag,tag))
