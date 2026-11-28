"""Drive an isolated host process, with a fresh local profile for patch preferences."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

def run(host, case, mode, output, scale=None, dismiss='close'):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    host = Path(host).resolve()
    hook = host.parent / 'python36/Lib/site-packages/flac7_language.pth'
    if hook.exists() != (mode == 'patched'):
        raise ValueError('The selected host and patch mode disagree')
    with tempfile.TemporaryDirectory(prefix='flac7qa-') as tmp:
        work = Path(tmp)
        casefile = work / (case + '.py')
        shutil.copyfile(Path(__file__).with_name(casefile.name), casefile)
        profile = work / 'profile'
        profile.mkdir()
        env = dict(os.environ, FLAC7_WORK=tmp, FLAC7_MODE=mode, FLAC7_DISMISS=dismiss, LOCALAPPDATA=str(profile),
                   FLAC7_TEST_DIR=tmp, FLAC7_TEST_OUTPUT=str(work/'result.json'))
        if scale:
            env['QT_SCALE_FACTOR'] = str(scale)
        info = subprocess.STARTUPINFO()
        info.dwFlags = subprocess.STARTF_USESHOWWINDOW
        proc = subprocess.Popen([str(host),'call',str(casefile)],cwd=tmp,env=env,startupinfo=info)
        try:
            limit = time.monotonic() + 360
            while time.monotonic() < limit:
                path = work / ('gui.json' if case == 'gui' else 'result.json')
                if path.exists():
                    try:
                        result = json.loads(path.read_text(encoding='utf-8'))
                    except ValueError:
                        time.sleep(.2)
                        continue
                    if 'error' in result:
                        raise RuntimeError(result['error'])
                    if case != 'gui' or 'residual_translations' in result:
                        if case == 'shutdown':
                            result['exit_code'] = proc.wait(timeout=30)
                            assert result['exit_code'] == 0 and result['timer_stopped'], result
                        output.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
                        for png in work.glob('screen-*.png'):
                            shutil.copyfile(png, output.with_name(output.stem+'-'+png.name))
                        return
                if proc.poll() is not None:
                    raise RuntimeError('Host exited before result: '+str(proc.returncode))
                time.sleep(.25)
            raise TimeoutError(case)
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=15)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('case',choices=['staged','performance','endurance','display','rollback','gui','churn','shutdown'])
    p.add_argument('mode',choices=['baseline','patched'])
    p.add_argument('--host',required=True)
    p.add_argument('--output',required=True)
    p.add_argument('--scale',type=float)
    p.add_argument('--dismiss',choices=['close','cancel'],default='close')
    a = p.parse_args()
    run(a.host,a.case,a.mode,a.output,a.scale,a.dismiss)
