"""Isolated GUI test. Force one refresh error and verify automatic recovery."""
import json
import os
import traceback
from pathlib import Path
from PySide2 import QtCore as C
import flac7_language as patch

def rollback_case():
    ctl = patch.controller
    if ctl is None or getattr(ctl, 'bar', None) is None:
        C.QTimer.singleShot(250, rollback_case)
        return
    original = ctl.menus
    try:
        ctl.china.trigger()
        assert ctl.changed
        def fail_once(*args):
            raise RuntimeError('FLAC7_TEST deliberate refresh failure')
        ctl.menus = fail_once
        ctl.refresh()
        result = {'english': not ctl.chinese, 'menu': ctl.bar.actions()[0].text(),
                  'remaining': len(ctl.changed), 'persisted': ctl.settings.value('language'),
                  'stock_translator_removed': not ctl.stock_active}
        assert all([result['english'], result['menu'] == '&File', result['remaining'] == 0,
                    result['persisted'] == 'en', result['stock_translator_removed']])
    except Exception:
        result = {'error': traceback.format_exc()}
    finally:
        ctl.menus = original
        ctl.china.trigger()
    Path(os.environ['FLAC7_TEST_OUTPUT']).write_text(json.dumps(result, indent=2), encoding='utf-8')

C.QTimer.singleShot(1500,rollback_case)
