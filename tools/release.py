"""Assemble and re-read the two alpha assets, using an explicit file allowlist."""
import hashlib
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from review_table import render

ROOT = Path(__file__).resolve().parents[1]
VERSION = '0.1.0-alpha'
DOCS = ['docs/images/menu.png','README.md','LICENSE','CONTRIBUTING.md','THIRD-PARTY.md','KNOWN_ISSUES.md','CHANGELOG.md','SECURITY.md',
        'TESTING.md','AUDIT.md','RELEASE_NOTES.md','reports/alpha.json','review/translations.html']
SOURCE = ['.gitattributes','.gitignore','.github/workflows/ci.yml',
          'installer/Setup.cs','src/flac7_language.pth','src/flac7_language/__init__.py',
          'src/flac7_language/runtime.py','src/flac7_language/resources/zh_CN.ts',
          'src/flac7_language/resources/zh_CN.qm']
TOOLS = ['build.ps1','catalog.py','collect.py','review_table.py','qualify.py','release.py','check-binaries.ps1']
TESTS = ['run_case.py','host_case.py','gui.py','measure.py','elastic.f3dat','rollback.py',
         'installer.py','staged.py','performance.py','endurance.py','display.py','churn.py','shutdown.py']
BIN = ['dist/Install.exe','dist/Uninstall.exe','dist/Restore-English.exe']

def digest(data):
    return hashlib.sha256(data).hexdigest()

def build(kind, names):
    out = ROOT / 'release' / ('FLAC3D7-zh_CN-v'+VERSION+'-'+kind+'.zip')
    tmp = out.with_suffix('.tmp')
    if len(set(names))!=len(names):
        raise ValueError('Duplicate manifest entry')
    # Scan current workstation identifiers in both normal and UTF-16 encodings.
    private = [str(ROOT), str(Path.home())]
    account = os.environ.get('USERNAME','')
    if len(account)>=4: private.extend(['Users/'+account,'Users\\'+account])
    with ZipFile(tmp,'w') as archive:
        for name in sorted(names):
            data=(ROOT/name).read_bytes()
            for token in private:
                for encoding in ('utf-8','utf-16-le'):
                    if token.casefold().encode(encoding) in data.lower():
                        raise ValueError('Local path found in '+name)
            info=ZipInfo(name,(2026,11,25,0,0,0))
            info.create_system=3
            info.external_attr=0o100644 << 16
            archive.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(tmp) as archive:
        if archive.namelist()!=sorted(names) or archive.testzip() is not None:
            raise ValueError('Invalid ZIP contents')
        for name in names:
            if archive.read(name)!=(ROOT/name).read_bytes():
                raise ValueError('ZIP verification failed: '+name)
    tmp.replace(out)
    return digest(out.read_bytes())+'  '+out.name

if __name__=='__main__':
    if (ROOT/'review/translations.html').read_bytes()!=render().encode('utf-8'):
        raise ValueError('Review table differs from TS; regenerate with review_table.py')
    dst=ROOT/'release'
    dst.mkdir(exist_ok=True)
    results=[build('windows-x64',DOCS+BIN),
             build('source',DOCS+SOURCE+['tools/'+s for s in TOOLS]+['tests/'+s for s in TESTS])]
    (dst/'SHA256SUMS.txt').write_bytes(('\n'.join(results)+'\n').encode('ascii'))
    print('\n'.join(results))
