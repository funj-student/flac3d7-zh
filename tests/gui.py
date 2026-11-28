"""Start with flac3d700_gui.exe call <gui.py> in a disposable working directory."""
import json
import os
import traceback
from pathlib import Path
from PySide2 import QtCore as C, QtWidgets as W
import flac7_language

dest = Path(os.environ['FLAC7_TEST_DIR'])
results = {}

def fail():
    results['error'] = traceback.format_exc()
    save()

def save():
    (dest / 'gui.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')

def inspect_options():
    try:
        dlg = W.QApplication.activeModalWidget()
        assert dlg.metaObject().className() == 'itasca3d::OptionsDialog'
        children = dlg.findChildren(W.QWidget)
        buttons = [b.text() for b in dlg.findChildren(W.QPushButton) if b.isVisible()]
        nav = dlg.findChild(W.QListWidget)
        results['options'] = [dlg.windowTitle(), buttons, type(nav.itemDelegate()).__name__, nav.item(0).text()]
        dlg.grab().save(str(dest / 'options.png'))
        assert dlg.windowTitle() == '\u9009\u9879'
        assert '\u53d6\u6d88' in buttons
        assert nav.item(0).text() == 'General'
        assert type(nav.itemDelegate()).__name__ == 'PageNames'
    except Exception:
        fail()
    finally:
        if W.QApplication.activeModalWidget(): W.QApplication.activeModalWidget().close()

def run():
    global ctl
    try:
        ctl = flac7_language.controller
        if ctl is None or getattr(ctl,'bar',None) is None:
            C.QTimer.singleShot(250,run)
            return
        modal = W.QApplication.activeModalWidget()
        if modal is not None and modal.metaObject().className() == 'itasca3d::StartupDlg':
            modal.close()
            C.QTimer.singleShot(400,run)
            return
        results['startup_language'] = ctl.chinese
        ctl.english.trigger()
        top = ctl.bar.actions()
        edit_menu = top[1].menu()
        def shortcuts():
            return [(a.text(),a.shortcut().toString()) for a in edit_menu.actions() if a.shortcut().toString()]
        original = shortcuts()
        edit = W.QLineEdit('Scale')
        edit.setModified(True)
        ctl.china.trigger()
        translated = shortcuts()
        assert [k for _,k in original] == [k for _,k in translated]
        assert edit.text() == 'Scale' and edit.isModified()
        results['shortcuts'] = [original, translated]
        results['qt_cancel'] = C.QCoreApplication.translate('QDialogButtonBox','Cancel')
        geom = ctl.bar.actionGeometry(ctl.entry)
        results['geometry'] = [ctl.bar.width(),ctl.bar.sizeHint().width(),ctl.bar.minimumWidth(),ctl.bar.maximumWidth(),geom.x(),geom.width(),ctl.bar.actionAt(geom.center()) == ctl.entry]
        results['titles'] = [a.text() for a in ctl.bar.actions()]
        loop = C.QEventLoop()
        C.QTimer.singleShot(1550,loop.quit)
        loop.exec_()
        widgets = W.QApplication.allWidgets()
        results['project_title'] = any(w.metaObject().className() == 'QLabel' and w.isVisible()
                                       and w.property('text') == 'Project' for w in widgets)
        assert results['project_title']
        ctl.main.grab().save(str(dest/'main.png'))
        from PySide2 import QtGui as G
        def click(widget, pos):
            for event, buttons in ((C.QEvent.MouseButtonPress, C.Qt.LeftButton), (C.QEvent.MouseButtonRelease, C.Qt.NoButton)):
                mouse = G.QMouseEvent(event, C.QPointF(pos), C.QPointF(widget.mapToGlobal(pos)),
                                      C.Qt.LeftButton, buttons, C.Qt.NoModifier)
                W.QApplication.sendEvent(widget, mouse)
        def select(action):
            buttons = [w for w in ctl.toolbar.findChildren(W.QWidget) if w.inherits('QToolButton')]
            results['toolbar_buttons'] = [(w.metaObject().className(),w.objectName(),w.isVisible()) for w in buttons]
            ext = next((w for w in buttons if w.isVisible() and ('ext' in w.objectName().lower()
                       or 'extension' in w.metaObject().className().lower())),None)
            if ext and ext.isVisible():
                results.setdefault('overflow', []).append(True)
                overflow = None
                def choose_row():
                    try:
                        assert ctl.menu.isVisible()
                        ctl.menu.grab().save(str(dest/'language.png'))
                        click(ctl.menu, ctl.menu.actionGeometry(action).center())
                    except Exception:
                        fail()
                        ctl.menu.close()
                        overflow.close()
                def open_submenu():
                    nonlocal overflow
                    try:
                        overflow = W.QApplication.activePopupWidget()
                        assert overflow is not None, ('Overflow popup did not open',ext.isEnabled(),
                            [(w.metaObject().className(),w.windowTitle()) for w in W.QApplication.topLevelWidgets() if w.isVisible()])
                        row = next(a for a in overflow.actions() if a.text() == ctl.menu.title())
                        assert overflow.isVisible()
                        overflow.setActiveAction(row)
                        C.QTimer.singleShot(250, choose_row)
                        W.QApplication.sendEvent(overflow,G.QKeyEvent(C.QEvent.KeyPress,C.Qt.Key_Right,C.Qt.NoModifier))
                    except Exception:
                        fail()
                        if overflow is not None:
                            overflow.close()
                C.QTimer.singleShot(250, open_submenu)
                click(ext, ext.rect().center())
            else:
                results.setdefault('overflow', []).append(False)
                click(ctl.bar, ctl.bar.actionGeometry(ctl.entry).center())
                assert ctl.menu.isVisible()
                click(ctl.menu, ctl.menu.actionGeometry(action).center())
            wait = C.QEventLoop()
            C.QTimer.singleShot(750, wait.quit)
            wait.exec_()
        select(ctl.english)
        assert not ctl.chinese
        select(ctl.china)
        assert ctl.chinese
        assert results['overflow'][0]
        results['mouse_switch'] = True
        tools_menu = top[2].menu()
        opts = tools_menu.actions()[0]
        C.QTimer.singleShot(1600, inspect_options)
        opts.trigger()
        ctl.english.trigger()
        assert shortcuts() == original
        results['english_qt_cancel'] = C.QCoreApplication.translate('QDialogButtonBox','Cancel')
        results['english_titles'] = [a.text() for a in ctl.bar.actions()]
        results['english_touched'] = len(ctl.changed)
        from flac7_language.runtime import widget_context
        residual = set()
        widgets = W.QApplication.allWidgets()
        for widget in widgets:
            for prop in ctl.roles.get(widget.metaObject().className(), ()):
                val = widget.property(prop)
                if isinstance(val, str) and any('\u4e00' <= ch <= '\u9fff' for ch in val):
                    context = widget_context(widget, prop)
                    if val in ctl.table.get(context, {}).values():
                        residual.add((context, val))
        results['residual_translations'] = sorted(residual)
        assert not residual, sorted(residual)[:4]
        # Leave Chinese selected after the test unless testing an English relaunch.
        ctl.china.trigger()
        save()
    except Exception:
        fail()

C.QTimer.singleShot(1600,run)
