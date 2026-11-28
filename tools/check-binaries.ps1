param([string]$Project = (Split-Path $PSScriptRoot -Parent))
$ErrorActionPreference = 'Stop'
foreach ($name in 'Install','Uninstall','Restore-English') {
    $path = Join-Path $Project "dist/$name.exe"
    $assembly = [Reflection.Assembly]::Load([IO.File]::ReadAllBytes($path))
    $expected = @{'hook' = 'src/flac7_language.pth'}
    if ($name -eq 'Install') {
        foreach ($asset in '__init__.py','runtime.py','resources/zh_CN.ts','resources/zh_CN.qm') {
            $expected[$asset] = "src/flac7_language/$asset"
        }
    }
    if (Compare-Object @($expected.Keys | Sort-Object) @($assembly.GetManifestResourceNames() | Sort-Object)) {
        throw "Unexpected resource list in $name"
    }
    foreach ($key in $expected.Keys) {
        $stream = $assembly.GetManifestResourceStream($key)
        try {
            $digest = (Get-FileHash -InputStream $stream -Algorithm SHA256).Hash
            if ($digest -ne (Get-FileHash (Join-Path $Project $expected[$key])).Hash) {
                throw "Embedded resource differs in $name ($key)"
            }
        } finally { $stream.Dispose() }
    }
    "$name embedded sources verified"
}
