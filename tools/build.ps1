param([string]$Compiler, [string]$LRelease)
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$package = Join-Path $project 'src/flac7_language'
$catalogArgs = @()
if ($LRelease) { $catalogArgs += @('--lrelease', $LRelease) }
& python (Join-Path $PSScriptRoot 'catalog.py') @catalogArgs
if ($LASTEXITCODE) { throw 'Catalog validation failed' }
if (!$Compiler) {
    $cache = Join-Path ([IO.Path]::GetTempPath()) 'flac7-language-tools/roslyn-4.8.0'
    $zip = Join-Path $cache 'compiler.zip'
    [IO.Directory]::CreateDirectory($cache) | Out-Null
    $expected = '37333F4F1E2CE55E621355D6DA651DC23D4CB5F94A8F76B9478816E87F110AD9'
    if (!(Test-Path $zip) -or (Get-FileHash $zip).Hash -ne $expected) {
        Invoke-WebRequest -UseBasicParsing -Uri 'https://api.nuget.org/v3-flatcontainer/microsoft.net.compilers.toolset/4.8.0/microsoft.net.compilers.toolset.4.8.0.nupkg' -OutFile $zip
    }
    if ((Get-FileHash $zip).Hash -ne $expected) { throw 'Compiler package checksum mismatch' }
    # A fresh extraction avoids reusing altered compiler files.
    $extract = Join-Path $cache 'expanded'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $Compiler = Join-Path $extract 'tasks/net472/csc.exe'
}
$framework = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319'
$dist = Join-Path $project 'dist'
[IO.Directory]::CreateDirectory($dist) | Out-Null
$common = @('/nologo','/noconfig','/nostdlib+','/deterministic+','/debug-','/codepage:65001','/target:winexe','/platform:x64','/optimize+')
foreach ($lib in 'mscorlib','System','System.Core','System.Windows.Forms','Microsoft.CSharp') {
    $common += "/reference:$(Join-Path $framework ($lib+'.dll'))"
}
$common += "/resource:$(Join-Path $project 'src/flac7_language.pth'),hook"
$payload = @()
foreach ($file in '__init__.py','runtime.py','resources/zh_CN.ts','resources/zh_CN.qm') {
    $payload += "/resource:$(Join-Path $package $file),$file"
}
foreach ($entry in @(@('Install','INSTALL'),@('Uninstall','UNINSTALL'),@('Restore-English','ENGLISH'))) {
    $embed = @()
    if ($entry[1] -eq 'INSTALL') { $embed = $payload }
    & $Compiler @common @embed "/define:$($entry[1])" "/out:$(Join-Path $dist ($entry[0]+'.exe'))" (Join-Path $project 'installer/Setup.cs')
    if ($LASTEXITCODE) { throw "Compile failed: $($entry[0])" }
}
