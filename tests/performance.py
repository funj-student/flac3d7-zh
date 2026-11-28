"""Time real solves/plot exports and real periodic GUI callbacks separately."""
import json
import os
import time
import traceback
from pathlib import Path
import itasca as it
from PySide2 import QtCore as C, QtWidgets as W
from time import perf_counter

result = {}
out = Path(os.environ['FLAC7_TEST_OUTPUT'])
phase = 'setup'
samples = {}
def pump(ms):
    loop = C.QEventLoop()
    C.QTimer.singleShot(ms,loop.quit)
    loop.exec_()

def series(name, n, fn):
    values = []
    for i in range(n):
        start = perf_counter()
        fn(i)
        values.append(round((perf_counter()-start)*1000,3))
    result[name] = values

try:
    ctl = None
    if os.environ['FLAC7_MODE'] == 'patched':
        import flac7_language
        ctl = flac7_language.controller
        ctl.china.trigger()
        sync = ctl.synchronize
        def measured(include_widgets):
            begin = perf_counter()
            try:
                return sync(include_widgets)
            finally:
                if include_widgets:
                    samples.setdefault(phase,[]).append(round(1000*(perf_counter()-begin),3))
        ctl.synchronize = measured
    it.command("python-reset-state false")
    it.command("""model new
model deterministic on
model large-strain off
zone create brick size 32 24 20
zone cmodel assign elastic
zone property density 2400 bulk 5e8 shear 3e8
zone gridpoint fix velocity range position-z 0
model gravity 0 0 -9.81
model cycle 5""")
    result['zones'] = it.zone.count()
    result['gridpoints'] = it.gridpoint.count()
    phase = 'solve'
    series('solve_150_cycles_ms',6,lambda i: it.command('model cycle 150'))
    phase = 'plot'
    it.command("plot create 'Review'\nplot item create zone contour displacement\nplot item create zone label group transparency 75")
    def draw(i):
        path = Path(os.environ['FLAC7_WORK'])/('plot%d.png'%i)
        it.command("plot export bitmap filename '{}'".format(path.as_posix()))
        assert path.stat().st_size > 1000
    series('plot_export_ms',4,draw)
    result['widgets'] = len(W.QApplication.allWidgets())
    if ctl:
        phase = 'manual'
        series('manual_scan_ms',25,lambda i:ctl.refresh())
    phase = 'idle'
    pump(12000)
    # Hidden controls represent extra allocated dialog pages in a busy desktop.
    holder = W.QDialog()
    widgets = [W.QLabel('Scale', holder) for i in range(2500)]
    result['widgets_stressed'] = len(W.QApplication.allWidgets())
    phase = 'hidden_controls'
    pump(12000)
    if ctl:
        phase = 'manual_stress'
        series('manual_stress_ms',25,lambda i:ctl.refresh())
        result['tracked_before_close'] = len(ctl.changed)
    holder.deleteLater()
    widgets.clear()
    phase = 'after_close'
    pump(1800)
    if ctl:
        result['tracked_after_close'] = len(ctl.changed)
        result['timer_interval_ms'] = ctl.timer.interval()
        ctl.synchronize = sync
    result['callback_ms'] = samples
    result['finished_cycle'] = it.cycle()
except Exception:
    result['error'] = traceback.format_exc()
out.write_text(json.dumps(result,indent=2),encoding='utf-8')
