"""Exercise a private copy of a licensed Windows GUI installation; leave the original alone."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--host',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--full',action='store_true',help='Also run performance, scaling and endurance')
    args=parser.parse_args()
    host=args.host.resolve()
    if host.name.lower()!='flac3d700_gui.exe' or not host.is_file():
        parser.error('Supply the FLAC3D 7.0 GUI executable')
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='flac7-qa-host-') as tmp:
        root=Path(tmp)
        bin_dir=root/'exe64'
        shutil.copytree(host.parent,bin_dir,ignore=shutil.ignore_patterns('doc','__pycache__','flac7_language_assets','flac7_language.pth'))
        shutil.copyfile(host.parent.parent/'baseversion.txt',root/'baseversion.txt')
        exe=bin_dir/host.name
        def setup(name):
            subprocess.run([str(ROOT/'dist'/(name+'.exe')),'--quiet','--host',str(exe)],check=True)
        def case(name,mode,scale=None):
            suffix=name+'-'+mode if scale is None else 'dpi-'+str(scale)
            cmd=[sys.executable,str(ROOT/'tests/host_case.py'),name,mode,'--host',str(exe),'--output',str(out/(suffix+'.json'))]
            if scale is not None: cmd+=['--scale',str(scale)]
            subprocess.run(cmd,check=True)
        case('staged','baseline')
        if args.full: case('performance','baseline')
        setup('Install')
        case('staged','patched')
        states=[json.loads((out/('staged-'+m+'.json')).read_text(encoding='utf-8')) for m in ('baseline','patched')]
        if states[0]!=states[1]: raise ValueError('Numerical results differ')
        case('gui','patched')
        case('rollback','patched')
        if args.full:
            case('performance','patched')
            for scale in (1,1.25,1.5,2): case('display','patched',scale)
            case('endurance','patched')
            case('churn','patched')
            case('shutdown','patched')
        setup('Uninstall')
        site=bin_dir/'python36/Lib/site-packages'
        if any((site/n).exists() for n in ('flac7_language.pth','flac7_language_assets')):
            raise ValueError('Unexpected files after uninstall')
    print('Completed real-host qualification:',out)

if __name__=='__main__':
    main()
