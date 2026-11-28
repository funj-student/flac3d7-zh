"""Called only by the isolated elastic.f3dat regression case."""
import hashlib
import json
import os
import traceback
from pathlib import Path
import itasca as it
from PySide2 import QtCore, QtWidgets

output = Path(os.environ['FLAC7_TEST_OUTPUT'])
try:
    def snapshot():
        result = {'cycle': it.cycle(), 'zones': it.zone.count(),
                  'gridpoints': it.gridpoint.count(), 'group': it.zone.find(1).group('Name')}
        for name, data in [('displacement', it.gridpointarray.disp()),
                           ('velocity', it.gridpointarray.vel()),
                           ('stress', it.zonearray.stress_flat())]:
            result[name] = {'sha256': hashlib.sha256(data.tobytes()).hexdigest(),
                            'min': float(data.min()), 'max': float(data.max())}
        return result

    before = snapshot()
    ui = []
    if os.environ.get('FLAC7_TEST_SWITCH') == '1':
        import flac7_language
        ctl = flac7_language.controller
        assert ctl.thread() == QtCore.QThread.currentThread()
        for i in range(20):
            ctl.english.trigger()
            assert ctl.bar.actions()[0].text() == '&File'
            ctl.china.trigger()
            assert ctl.bar.actions()[0].text() == '\u6587\u4ef6(&F)', (
                i, ctl.chinese, ctl.china.isEnabled(), ctl.bar.actions()[0].text())
        ui = [a.text() for a in ctl.bar.actions()]
    after = snapshot()
    assert before == after
    it.command('model cycle 20')
    record = {'before': before, 'after': after, 'continued': snapshot(), 'menus': ui}
except Exception:
    record = {'error': traceback.format_exc()}
output.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding='utf-8')
