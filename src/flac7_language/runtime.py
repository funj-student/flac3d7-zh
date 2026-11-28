"""FLAC3D UI adapter. All functions that access widgets run on the GUI thread."""
from pathlib import Path
from time import perf_counter
import xml.etree.ElementTree as ET
from PySide2 import QtCore as C, QtWidgets as W, shiboken2
from . import STATE, log_error

ASSETS = Path(__file__).resolve().parent / 'resources'
LANG_MENU = 'Language / 语言'
BAR_OWNER = 'MainWindowMenuToolBar'
PROPERTY_TYPES = {'QLabel': 'text', 'QCheckBox': 'text', 'QRadioButton': 'text',
                  'QPushButton': 'text', 'QGroupBox': 'title', 'QToolButton': 'text',
                  'itascaxd::ItascaToolButton': 'text',
                  'itasca3d::StartupDlg': 'windowTitle', 'itasca3d::OptionsDialog': 'windowTitle'}


def widget_context(widget, prop):
    cls = widget.metaObject().className()
    parents = []
    parent = widget.parentWidget()
    while parent:
        parents.append(parent)
        owner = parent.metaObject().className()
        if '::' in owner:
            return 'widget/{}/{}/{}'.format(owner, cls, prop)
        parent = parent.parentWidget()
    return ''


def authored_source(obj, prop):
    current = obj.property(prop)
    if obj.property('_fl7_dst_' + prop) == current:
        return obj.property('_fl7_src_' + prop) or current
    return current


class PageNames(W.QStyledItemDelegate):
    """Change only the painted display text on the Options navigation list."""
    def __init__(self, parent, names):
        super().__init__(parent)
        self.names = names

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.text = self.names.get(option.text, option.text)


class Controller(C.QObject):
    @C.Slot()
    def attach(self):
        try:
            self.app = C.QCoreApplication.instance()
            self.main = self.toolbar = self.bar = self.menu = None
            self.translator = C.QTranslator(self)
            self.standard = C.QTranslator(self)
            stock = Path(W.__file__).parent / 'translations' / 'qt_zh_CN.qm'
            self.stock_available = self.standard.load(str(stock))
            self.stock_active = False
            self.navigation = {}
            if not self.translator.load(str(ASSETS / 'zh_CN.qm')):
                raise ValueError('Unreadable zh_CN.qm')
            self.table = {}
            self.sources = set()
            self.roles = {}
            tree = ET.parse(str(ASSETS / 'zh_CN.ts'))
            for ctx in tree.findall('context'):
                name = ctx.findtext('name')
                entries = self.table[name] = {}
                for msg in ctx.findall('message'):
                    if msg.find('translation').get('type') == 'unfinished':
                        continue
                    source = msg.findtext('source')
                    translation = self.translator.translate(name, source)
                    if not translation or translation != msg.findtext('translation'):
                        raise ValueError('TS and QM disagree: ' + name + ' / ' + source)
                    entries[source] = translation
                    if name.startswith('widget/'):
                        self.sources.add(source)
                        owner, cls, prop = name.split('/')[1:]
                        if prop not in ('title', 'text', 'windowTitle', 'toolTip'):
                            raise ValueError('Unsupported widget property ' + prop)
                        self.roles.setdefault(cls, set()).add(prop)
            self.settings = C.QSettings(str(STATE / 'language.ini'), C.QSettings.IniFormat)
            self.chinese = self.settings.value('language', 'zh_CN') == 'zh_CN'
            self.changed = {}
            self.needs_restore = False
            self.busy = False
            self.timer = C.QTimer(self)
            self.timer.setInterval(700)
            self.timer.timeout.connect(self.refresh)
            self.app.aboutToQuit.connect(self.timer.stop)
            self.timer.start()
            self.refresh()
        except Exception:
            log_error()

    def bind_bar(self):
        if self.bar is not None and shiboken2.isValid(self.bar):
            return True
        self.main = next((w for w in W.QApplication.topLevelWidgets()
                          if w.metaObject().className() == 'flac::MainWindowFLAC'), None)
        if self.main is None:
            return False
        self.toolbar = self.main.findChild(W.QToolBar, BAR_OWNER)
        if self.toolbar is None:
            return False
        self.bar = self.toolbar.findChild(W.QMenuBar)
        if self.bar is None:
            return False
        self.menu = W.QMenu(LANG_MENU, self.bar)
        self.menu.setObjectName('FLAC3D7LanguageMenu')
        self.group = W.QActionGroup(self.menu)
        self.english = self.add_choice('English', False)
        self.china = self.add_choice('简体中文', True)
        self.entry = self.menu.menuAction()
        self.bar.addAction(self.entry)
        self.update_checks()
        return True

    def add_choice(self, title, chinese):
        action = W.QAction(title, self.menu)
        action.setCheckable(True)
        self.group.addAction(action)
        self.menu.addAction(action)
        action.triggered.connect(lambda checked=False: self.choose(chinese))
        return action

    def update_checks(self):
        self.english.setChecked(not self.chinese)
        self.china.setChecked(self.chinese)

    def choose(self, chinese):
        self.chinese = chinese
        self.timer.start()
        self.refresh()
        self.update_checks()
        self.persist()

    def persist(self):
        self.settings.setValue('language', 'zh_CN' if self.chinese else 'en')
        self.settings.sync()
        if self.settings.status() != C.QSettings.NoError:
            try:
                raise OSError('Unable to persist language preference')
            except OSError:
                log_error()

    def restore(self):
        if self.stock_active:
            self.app.removeTranslator(self.standard)
            self.stock_active = False
        for view, (old, delegate) in list(self.navigation.items()):
            if shiboken2.isValid(view) and shiboken2.isValid(old) and view.itemDelegate() == delegate:
                view.setItemDelegate(old)
            if shiboken2.isValid(delegate):
                delegate.deleteLater()
        self.navigation.clear()
        if not self.needs_restore:
            return
        # PySide 5.11 can invalidate a wrapper while the C++ widget lives on.
        # Read the record from the live QObject even when its wrapper changed.
        widgets = W.QApplication.allWidgets()
        objects = set(widgets)
        if self.main is not None and shiboken2.isValid(self.main):
            objects.update(self.main.findChildren(W.QAction))
        objects.update(obj for obj, prop in self.changed if shiboken2.isValid(obj))
        for widget in widgets:
            if isinstance(widget, (W.QMenu, W.QMenuBar)):
                objects.update(widget.actions())
        for obj in objects:
            if not shiboken2.isValid(obj):
                continue
            for prop in ('text','title','windowTitle','toolTip'):
                dst = obj.property('_fl7_dst_' + prop)
                if dst is not None:
                    if obj.property(prop) == dst:
                        obj.setProperty(prop, obj.property('_fl7_src_' + prop))
                    obj.setProperty('_fl7_src_' + prop, None)
                    obj.setProperty('_fl7_dst_' + prop, None)
        self.changed.clear()
        self.needs_restore = False

    def apply(self, obj, prop, context):
        current = obj.property(prop)
        key = (obj, prop)
        previous = obj.property('_fl7_dst_' + prop)
        if previous is not None:
            if current == previous:
                return obj.property('_fl7_src_' + prop)
            obj.setProperty('_fl7_src_' + prop, None)
            obj.setProperty('_fl7_dst_' + prop, None)
            self.changed.pop(key, None)
        translated = self.table.get(context, {}).get(current)
        if translated and translated != current:
            self.needs_restore = True
            obj.setProperty('_fl7_src_' + prop, current)
            obj.setProperty('_fl7_dst_' + prop, translated)
            # Widgets are rediscovered during restore. Keep only otherwise
            # unreachable QAction wrappers; original strings live on the QObject.
            if isinstance(obj, W.QAction):
                self.changed[key] = True
            if not obj.setProperty(prop, translated):
                raise RuntimeError('Qt rejected property ' + prop)
        return current

    def menus(self, menu, context='menu', retained=None):
        if retained is None:
            retained = []
        for action in menu.actions():
            if action == self.entry or action.isSeparator():
                continue
            if context == 'menu/&File':
                child = action.menu()
                if child is not None:
                    retained.append(child)
                    shortcuts = {a.shortcut().toString() for a in child.actions()}
                    if {'Ctrl+S', 'Ctrl+W', 'Ctrl+P'}.issubset(shortcuts):
                        # The host replaces this submenu title with the document name.
                        self.menus(child, 'menu/&File/Item', retained)
                        continue
            source = self.apply(action, 'text', context)
            branch = context + '/' + source
            if branch in self.table:
                sub = action.menu()
                if sub is not None:
                    retained.append(sub)
                    if not sub.property('_flac7zh_hook'):
                        sub.aboutToShow.connect(self.update_menus)
                        sub.setProperty('_flac7zh_hook', True)
                    self.menus(sub, branch, retained)

    @C.Slot()
    def update_menus(self):
        if self.chinese and not self.busy:
            self.synchronize(False)

    @C.Slot()
    def refresh(self):
        start = perf_counter()
        self.synchronize(True)
        # Limit repeated GUI work when a complex workspace makes a scan expensive.
        interval = min(2000, max(700, int((perf_counter() - start) * 100000)))
        if self.timer.interval() != interval:
            self.timer.setInterval(interval)

    def synchronize(self, include_widgets):
        if self.busy:
            return
        self.busy = True
        try:
            if not self.bind_bar():
                return
            if self.entry not in self.bar.actions():
                self.bar.addAction(self.entry)
            if not self.chinese:
                self.restore()
                return
            if self.stock_available and not self.stock_active:
                self.stock_active = self.app.installTranslator(self.standard)
            self.menus(self.bar)
            if include_widgets:
                # Holding the snapshot also keeps old PySide wrappers for ancestors alive.
                widgets = W.QApplication.allWidgets()
                for widget in widgets:
                    if not widget.isVisible():
                        continue
                    cls = widget.metaObject().className()
                    if cls == 'QListWidget' and widget not in self.navigation:
                        parent = widget.parentWidget()
                        if parent and parent.metaObject().className() == 'itasca3d::OptionsDialog':
                            old = widget.itemDelegate()
                            if old.metaObject().className() == 'QStyledItemDelegate':
                                delegate = PageNames(widget, self.table['options/pages'])
                                self.navigation[widget] = old, delegate
                                widget.setItemDelegate(delegate)
                    for prop in self.roles.get(cls, ()):
                        if widget.property(prop) in self.sources:
                            self.apply(widget, prop, widget_context(widget, prop))
                for key in list(self.changed):
                    if not shiboken2.isValid(key[0]):
                        self.changed.pop(key)
                for view in list(self.navigation):
                    if not shiboken2.isValid(view):
                        del self.navigation[view]
        except Exception:
            log_error()
            self.timer.stop()
            self.chinese = False
            try:
                self.restore()
                if self.menu is not None and shiboken2.isValid(self.menu):
                    self.update_checks()
            except Exception:
                log_error()
            self.persist()
        finally:
            self.busy = False
