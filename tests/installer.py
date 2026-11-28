"""Check installer transactions on a private directory using the installed host's components."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser()
backend = parser.add_mutually_exclusive_group(required=True)
backend.add_argument('--host', type=Path)
backend.add_argument('--fixture', action='store_true', help='Use stand-ins for installer-only CI')
parser.add_argument('--output', required=True, type=Path)
args = parser.parse_args()
dist = Path(__file__).resolve().parents[1] / 'dist'
host = args.host.resolve() if args.host else None
files = ['flac3d700_gui.exe','Qt5Core.dll','Qt5Widgets.dll','python36.dll',
         'python36/Lib/site-packages/PySide2/QtCore.pyd','python36/Lib/site-packages/PySide2/QtWidgets.pyd',
         'python36/Lib/site-packages/PySide2/shiboken2.pyd','python36/Lib/site-packages/PySide2/__init__.py']
with tempfile.TemporaryDirectory(prefix='FLAC7 installer test ') as tmp:
    root = Path(tmp)
    bin_dir = root / 'exe64'
    for name in files:
        target = bin_dir / name
        target.parent.mkdir(parents=True,exist_ok=True)
        if host:
            shutil.copyfile(str(host.parent / name),str(target))
        elif name.endswith('.py'):
            target.write_text('__version__ = "5.11.0"\n')
        else:
            shutil.copyfile(dist / 'Install.exe', target)
    (bin_dir / 'translations').mkdir()
    if host:
        shutil.copyfile(str(host.parent.parent / 'baseversion.txt'),str(root / 'baseversion.txt'))
    else:
        (root / 'baseversion.txt').write_text('#define MAJOR_VERSION 7\n')
    def digest():
        return {n: hashlib.sha256((bin_dir / n).read_bytes()).hexdigest() for n in files}
    def invoke(name, expected=0):
        result = subprocess.run([str(dist / (name + '.exe')), '--quiet', '--host', str(root)],
                                env=dict(os.environ, LOCALAPPDATA=str(root / 'profile')),
                                stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        assert result.returncode == expected, (name, result.returncode, result.stderr)
    before = digest()
    site = bin_dir / 'python36/Lib/site-packages'
    hook = site / 'flac7_language.pth'
    assets = site / 'flac7_language_assets'
    hook.write_bytes(b'# pre-existing file\n')
    invoke('Install',1)
    assert hook.read_bytes() == b'# pre-existing file\n' and not assets.exists()
    hook.unlink()
    hook.write_bytes(b'# FLAC3D7-Language managed entry v1\nforeign additions\n')
    invoke('Uninstall',1)
    assert hook.read_bytes().endswith(b'foreign additions\n')
    hook.unlink()
    invoke('Install')
    original = hook.read_bytes()
    invoke('Install')
    assert hook.read_bytes() == original
    # Deny replacement on Windows after payload verification; the active file must survive.
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    open_handle = kernel.CreateFileW
    open_handle.argtypes = [wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,
                            wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    open_handle.restype = wintypes.HANDLE
    lock = open_handle(str(hook), 0x80000000, 1, None, 3, 0, None)
    assert lock != ctypes.c_void_p(-1).value
    try:
        invoke('Install',1)
        assert hook.read_bytes() == original
    finally:
        kernel.CloseHandle(wintypes.HANDLE(lock))
    state = root / 'profile/FLAC3D7-Language/language.ini'
    state.parent.mkdir(parents=True)
    state.write_text('[General]\nlanguage=zh_CN\nother=42\n[Local]\nname=keep\n')
    invoke('Restore-English')
    assert state.read_text() == '[General]\nlanguage=en\nother=42\n[Local]\nname=keep\n'
    # Recovery must work even when the host cannot import the bindings.
    component = bin_dir / files[-1]
    backup = component.with_suffix('.backup')
    component.rename(backup)
    invoke('Uninstall')
    backup.rename(component)
    assert not hook.exists() and not assets.exists()
    invoke('Uninstall')
    assert before == digest()
    invoke('Install')
    active = hook.read_text().splitlines()[1]
    asset = site / active / 'flac7_language/runtime.py'
    saved = asset.read_bytes()
    asset.write_bytes(saved + b'\n# Local edit\n')
    invoke('Uninstall',1)
    assert not hook.exists() and asset.read_bytes().endswith(b'# Local edit\n')
    asset.write_bytes(saved)
    invoke('Uninstall')
    assert not assets.exists() and before == digest()
    args.output.write_text(json.dumps({'scope':'real component copies' if host else 'installer-only stand-ins',
        'edited_payload_retained_and_retry_succeeded':True,
        'restore_preserves_extra_keys':True,'recovery_with_missing_component':True,
        'modified_marker_preserved':True,'same_path_with_spaces':True, 'foreign_file_preserved':True,'install_twice':True,
        'locked_commit_previous_hook_preserved':True,'uninstall_twice':True,'payload_removed':True,
        'component_sha256_unchanged':before}, indent=2),encoding='utf-8')
    print(args.output)
