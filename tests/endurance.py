"""Three-minute large-mesh solve; sample RSS and live UI state after each block."""
import ctypes
from ctypes import wintypes
import time
import os
import traceback
import json
from pathlib import Path
import itasca as it
from PySide2 import QtWidgets as W
import flac7_language

class Memory(ctypes.Structure):
    _fields_ = [('cb',wintypes.DWORD),('faults',wintypes.DWORD)] + [
        (name,ctypes.c_size_t) for name in ('peak_rss','rss','peak_paged','paged','peak_np','np','pagefile','peak_pagefile','private')]
def memory():
    m=Memory()
    m.cb=ctypes.sizeof(m)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(-1),ctypes.byref(m),m.cb):
        raise ctypes.WinError()
    return round(m.private/1048576,2)
data = {'samples':[]}
try:
    ctl=flac7_language.controller
    ctl.china.trigger()
    it.command("""python-reset-state false
model new
model deterministic on
model large-strain off
zone create brick size 48 40 40
zone cmodel assign elastic
zone property density 2400 bulk 5e8 shear 3e8
zone gridpoint fix velocity range position-z 0
model gravity 0 0 -9.81""")
    data['zones']=it.zone.count()
    data['points']=it.gridpoint.count()
    elapsed=[]
    sync=ctl.synchronize
    def probe(full):
        start=time.perf_counter()
        try:
            return sync(full)
        finally:
            if full: elapsed.append(round((time.perf_counter()-start)*1000,3))
    ctl.synchronize=probe
    start=time.perf_counter()
    while time.perf_counter()-start<180:
        it.command('model cycle 150')
        data['samples'].append([round(time.perf_counter()-start,2),it.cycle(),memory(),
                                len(ctl.changed),len(W.QApplication.allWidgets())])
    ctl.synchronize=sync
    data['callback_ms']=elapsed
    assert elapsed and data['samples'][-1][1]>0
except Exception:
    data['error']=traceback.format_exc()
Path(os.environ['FLAC7_TEST_OUTPUT']).write_text(json.dumps(data,indent=2),encoding='utf-8')
