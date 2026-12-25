"""Whitelisted secondary tasks, launched only under the original night supervisor."""
def restart(path,slots,mask):
    # Immutable readiness journal per worker incarnation. The first warm-up stays intact.
    import nightfixed as h
    h.folder=path;h.config=h.read(path/'spec.json')
    h.faulthandler.enable();h.boot(path,slots,mask)
    h.put(path/'ready'/f'{h.lab.slot}-{h.os.getpid()}-{h.time.time_ns()}',dict(pid=h.os.getpid(),at=h.now()))
def run(what,*argv):
    if what in ('earlybuild','dosebuild','late_diag','budget_fit','relay'):
        import importlib
        return importlib.import_module(what).run(*argv)
    if what=='resolve':
        import resolve_cases
        return resolve_cases.run(*argv)
    if what=='pairfit':
        import pairfit
        return pairfit.run(*argv)
    if what=='compact':
        import compactfixed
        return compactfixed.run(*argv)
    if what=='fixed':
        import nightfixed
        if len(argv)>8 and argv[8]=='1':nightfixed.init=restart
        return nightfixed.run(*argv)
    if what in ('teach','fit'):
        import importlib
        return importlib.import_module('student_'+what).run(*argv)
    if what=='reuse':
        import future_panel
        return future_panel.work(*argv)
    raise ValueError(what)
