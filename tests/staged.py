"""Mohr-Coulomb loading, excavation, project/model restore and deterministic replay."""
import hashlib
import json
import os
import traceback
from pathlib import Path
import itasca as it
import numpy as np

work = Path(os.environ['FLAC7_WORK'])
report = {}
def snapshot():
    zones = sorted(it.zone.list(), key=lambda z: z.id())
    flags = np.array([z.state(False) for z in zones],dtype='<i4')
    values = {'cycle': it.cycle(), 'zones': len(zones), 'plastic': int((flags != 0).sum()),
              'null': sum(z.model() == 'null' for z in zones)}
    for name, arr in [('plastic_flags',flags),('zone_ids',it.zonearray.ids()),
                      ('stress',it.zonearray.stress_flat()),('displacement',it.gridpointarray.disp()),
                      ('velocity',it.gridpointarray.vel())]:
        assert np.isfinite(arr).all(),name
        values[name] = hashlib.sha256(arr.tobytes()).hexdigest()
    return values

try:
    it.command("python-reset-state false")
    it.command("""model new
model deterministic on
model large-strain off
zone create brick size 16 12 12 point 0 (0,0,0) point 1 (16,0,0) point 2 (0,12,0) point 3 (0,0,12)
zone cmodel assign mohr-coulomb
zone property density 2400 bulk 5e8 shear 3e8 cohesion 1000 friction 24 tension 100
zone group 'Drive' range position-x 6 10 position-y 4 8 position-z 4 8
zone gridpoint fix velocity range position-z 0
model gravity 0 0 -9.81
zone face apply stress-normal -2e5 range position-z 12
model solve cycles 150""")
    report['loaded'] = snapshot()
    assert report['loaded']['plastic'] > 0
    if os.environ['FLAC7_MODE'] == 'patched':
        import flac7_language
        ctl = flac7_language.controller
        ctl.english.trigger()
        ctl.china.trigger()
        assert ctl.bar.actions()[0].text() == '\u6587\u4ef6(&F)'
        assert snapshot() == report['loaded']
    it.command("zone cmodel assign null range group 'Drive'")
    it.command('model solve cycles 100')
    report['excavated'] = snapshot()
    assert report['excavated']['null'] == 64
    sav = (work / 'stage.sav').as_posix()
    prj = (work / 'stage.f3prj').as_posix()
    it.command("model save '{}'".format(sav))
    it.command("project save '{}'".format(prj))
    assert Path(prj).stat().st_size > 0 and Path(sav).stat().st_size > 0
    it.command('model solve cycles 80')
    report['continued'] = snapshot()
    it.command("project restore '{}'".format(prj))
    it.command("model restore '{}'".format(sav))
    report['restored'] = snapshot()
    assert report['restored'] == report['excavated']
    it.command('model solve cycles 80')
    report['replayed'] = snapshot()
    assert report['replayed'] == report['continued']
except Exception:
    report['error'] = traceback.format_exc()
Path(os.environ['FLAC7_TEST_OUTPUT']).write_text(json.dumps(report,indent=2),encoding='utf-8')
