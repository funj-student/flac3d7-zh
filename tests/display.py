"""Verify native bar and Options dialog at requested client sizes, in logical pixels."""
from pathlib import Path
import json
import os
import traceback
from time import perf_counter
from PySide2 import QtCore as C, QtGui as G, QtWidgets as W
import flac7_language

work = Path(os.environ['FLAC7_WORK'])
data = {'requested_scale': os.environ.get('QT_SCALE_FACTOR','default'), 'windows': []}
def settle(ms):
    loop = C.QEventLoop()
    C.QTimer.singleShot(ms,loop.quit)
    loop.exec_()

def run():
    try:
        ctl = flac7_language.controller
        if ctl is None or getattr(ctl,'bar',None) is None:
            C.QTimer.singleShot(250,run)
            return
        modal = W.QApplication.activeModalWidget()
        if modal and modal.metaObject().className() == 'itasca3d::StartupDlg':
            modal.close()
        ctl.china.trigger()
        screen = ctl.main.windowHandle().screen()
        data['logical_screen'] = [screen.size().width(), screen.size().height()]
        available = screen.availableGeometry()
        data['available_screen'] = [available.x(),available.y(),available.width(),available.height()]
        data['logical_dpi'] = screen.logicalDotsPerInch()
        data['dpr'] = ctl.main.devicePixelRatioF()
        ctl.main.showNormal()
        for width,height in [(1024,768),(1366,768),(1920,1080)]:
            ctl.main.resize(width,height)
            settle(800)
            bar = ctl.bar
            buttons = [w for w in bar.findChildren(W.QWidget) if w.objectName()=='qt_menubar_ext_button' and w.isVisible()]
            visible_width = min([bar.width()] + [w.x() for w in buttons])
            visible = []
            for action in bar.actions():
                rect = bar.actionGeometry(action)
                if rect.width()>0 and rect.right()<visible_width and action.text():
                    assert bar.actionAt(rect.center()) == action
                    visible.append(action.text())
            assert visible and (buttons or ctl.entry.text() in visible)
            image = bar.grab()
            assert image.save(str(work/('screen-'+str(width)+'.png')))
            data['windows'].append({'requested':[width,height], 'actual':[ctl.main.width(),ctl.main.height()],
                'bar_width':bar.width(), 'visible':visible, 'overflow':bool(buttons)})
        def inspect():
            try:
                dlg = W.QApplication.activeModalWidget()
                assert dlg and dlg.metaObject().className()=='itasca3d::OptionsDialog'
                while dlg.windowTitle()!='\u9009\u9879' and perf_counter()-opened<5:
                    settle(100)
                data['observed_by_ms']=round((perf_counter()-opened)*1000)
                assert dlg.windowTitle()=='\u9009\u9879', dlg.windowTitle()
                metrics=[]
                bounds=dlg.frameGeometry()
                data['dialog_fully_on_screen']=available.contains(bounds)
                data['dialog_frame']=[bounds.x(),bounds.y(),bounds.width(),bounds.height()]
                data['button_centers_on_screen']=[]
                for b in dlg.findChildren(W.QPushButton):
                    if b.isVisible() and b.text():
                        width=b.fontMetrics().boundingRect(b.text().replace('&','')).width()
                        metrics.append([b.text(),b.width(),width])
                        data['button_centers_on_screen'].append(available.contains(b.mapToGlobal(b.rect().center())))
                data['dialog_buttons']=metrics
                assert metrics and all(w>=text for _,w,text in metrics)
            except Exception:
                data['error']=traceback.format_exc()
            finally:
                if W.QApplication.activeModalWidget(): W.QApplication.activeModalWidget().close()
        roots = ctl.bar.actions()
        menu = roots[2].menu()
        opened=perf_counter()
        C.QTimer.singleShot(250,inspect)
        menu.actions()[0].trigger()
    except Exception:
        data['error']=traceback.format_exc()
    Path(os.environ['FLAC7_TEST_OUTPUT']).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
C.QTimer.singleShot(1800,run)
