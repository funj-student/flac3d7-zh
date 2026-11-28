"""Repeat the native options dialog lifecycle, checking that live delegates remain bounded."""
import os
import json
import traceback
from time import perf_counter
from pathlib import Path
from PySide2 import QtCore as C, QtWidgets as W
results = {'samples': [], 'scan_after_close_ms': [], 'dismiss':os.environ.get('FLAC7_DISMISS','close')}

def run():
    try:
        ctl=None
        if os.environ['FLAC7_MODE']=='patched':
            import flac7_language
            ctl=flac7_language.controller
            if ctl is None or getattr(ctl,'bar',None) is None:
                C.QTimer.singleShot(250,run)
                return
        modal=W.QApplication.activeModalWidget()
        if modal and modal.metaObject().className()=='itasca3d::StartupDlg':
            modal.close()
        main=next(w for w in W.QApplication.topLevelWidgets() if w.metaObject().className()=='flac::MainWindowFLAC')
        toolbar=main.findChild(W.QToolBar,'MainWindowMenuToolBar')
        bar=toolbar.findChild(W.QMenuBar)
        roots=bar.actions()
        tools_menu=roots[2].menu()
        options=tools_menu.actions()[0]
        for i in range(30):
            if ctl: ctl.china.trigger()
            def inspect():
                dlg=W.QApplication.activeModalWidget()
                try:
                    assert dlg and dlg.metaObject().className()=='itasca3d::OptionsDialog'
                    if ctl:
                        ctl.refresh()
                        assert dlg.windowTitle()=='\u9009\u9879'
                        views=dlg.findChildren(W.QListWidget)
                        assert any(type(v.itemDelegate()).__name__=='PageNames' for v in views)
                except Exception:
                    results['error']=traceback.format_exc()
                finally:
                    if dlg and results['dismiss']=='cancel':
                        cancel=next(b for b in dlg.findChildren(W.QPushButton) if b.text() in ('Cancel','\u53d6\u6d88'))
                        cancel.click()
                    elif dlg: dlg.close()
            C.QTimer.singleShot(100,inspect)
            options.trigger()
            loop=C.QEventLoop()
            C.QTimer.singleShot(100,loop.quit)
            loop.exec_()
            if ctl and i in (0,9,19,29):
                start=perf_counter()
                ctl.refresh()
                results['scan_after_close_ms'].append([i+1,round((perf_counter()-start)*1000,2)])
            if ctl: ctl.english.trigger()
            results['samples'].append([len(ctl.changed) if ctl else 0,len(ctl.navigation) if ctl else 0,len(W.QApplication.allWidgets())])
            if 'error' in results: break
        assert all(a==0 and b==0 for a,b,c in results['samples'])
    except Exception:
        results['error']=traceback.format_exc()
    Path(os.environ['FLAC7_TEST_OUTPUT']).write_text(json.dumps(results),encoding='utf-8')
C.QTimer.singleShot(1400,run)
