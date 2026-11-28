"""Observe normal Qt event-loop shutdown in an isolated empty test session."""
import json
import os
from pathlib import Path
from PySide2 import QtCore as C, QtWidgets as W
import flac7_language

def close():
    ctl=flac7_language.controller
    if ctl is None or getattr(ctl,'bar',None) is None:
        C.QTimer.singleShot(250,close)
        return
    # A modal startup notification can precede main window interaction.
    dlg=W.QApplication.activeModalWidget()
    if dlg and dlg.metaObject().className()=='itasca3d::StartupDlg': dlg.close()
    def observed():
        Path(os.environ['FLAC7_TEST_OUTPUT']).write_text(json.dumps({
            'about_to_quit':True,'timer_stopped':not ctl.timer.isActive()}))
    ctl.app.aboutToQuit.connect(observed)
    ctl.app.quit()
C.QTimer.singleShot(1500,close)
