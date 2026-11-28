"""Run with 'program call' inside FLAC3D after visiting a pane or opening a menu."""
def collect():
    import json
    import os
    from pathlib import Path
    from flac7_language import controller as ctl, STATE
    from flac7_language.runtime import W, C, PROPERTY_TYPES, widget_context, authored_source

    if ctl is None or ctl.bar is None or C.QThread.currentThread() != ctl.thread():
        raise RuntimeError('Run from the FLAC3D GUI after its Language menu appears.')
    rows = set()
    def source(obj, prop):
        return authored_source(obj, prop)

    def scan(menu, context):
        for action in menu.actions():
            if action.isSeparator() or action == ctl.entry:
                continue
            text = source(action, 'text')
            if not text:
                continue
            child = action.menu()
            if context == 'menu/&File' and child:
                keys = {a.shortcut().toString() for a in child.actions()}
                if {'Ctrl+S', 'Ctrl+P', 'Ctrl+W'}.issubset(keys):
                    scan(child, 'menu/&File/Item')
                    continue
            if context in ('menu/&Documents','menu/&File/&Recent Projects'):
                continue
            if context == 'menu/&Layout' and text not in ctl.table.get(context, {}):
                continue
            rows.add((context, text))
            if child:
                scan(child, context + '/' + text)

    scan(ctl.bar, 'menu')
    widgets = W.QApplication.allWidgets()
    for obj in widgets:
        cls = obj.metaObject().className()
        props = set(ctl.roles.get(cls, ()))
        if cls in PROPERTY_TYPES:
            props.add(PROPERTY_TYPES[cls])
        for prop in props:
            context = widget_context(obj, prop)
            if not context or 'DockWidgetTitleBar' in context:
                continue
            text = source(obj, prop)
            if text and len(text) < 1500:
                rows.add((context, text))
    STATE.mkdir(parents=True, exist_ok=True)
    target = STATE / 'candidates.json'
    lock = C.QLockFile(str(target) + '.lock')
    if not lock.tryLock(0):
        raise RuntimeError('Another instance is updating the candidate file; retry collection.')
    try:
        if target.exists():
            rows.update(tuple(row) for row in json.loads(target.read_text(encoding='utf-8')))
        tmp = STATE / ('candidates-%s.tmp' % os.getpid())
        tmp.write_text(json.dumps(sorted(rows),ensure_ascii=False,indent=2), encoding='utf-8')
        os.replace(str(tmp), str(target))
    finally:
        lock.unlock()
    print(str(target), len(rows))

collect()
