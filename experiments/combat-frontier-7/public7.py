"""Explicit named configurations for research runs."""
def params(name):
    if name.startswith('G_'):
        from concord7 import params as parse
        return parse(name)
    from delivery7 import resolve
    return resolve(name)
def dispatch(q,cfg,plan,lane):
    from concord7 import dispatch as drive
    return drive(q,cfg,plan,lane)
