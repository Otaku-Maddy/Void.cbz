param([switch]$SkipInstaller)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\..')
function Check-Native { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
if (!(Test-Path '.venv-build\Scripts\python.exe')) { py -3.13 -m venv .venv-build; Check-Native }
$python = '.\.venv-build\Scripts\python.exe'
& $python -c "import struct,sys; assert sys.platform=='win32' and struct.calcsize('P')==8"; Check-Native
& $python -m pip install -r requirements-build.txt; Check-Native
& $python -m unittest discover -s tests -v; Check-Native
& $python -m PyInstaller --noconfirm --clean --onedir --windowed --name Void.cbz --icon assets/tankobon.ico --version-file packaging/windows/version.txt main.py; Check-Native
if (!(Test-Path 'dist\Void.cbz\Void.cbz.exe')) { throw 'Executable missing' }
if ($SkipInstaller) { exit 0 }
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($compiler) { $iscc = $compiler.Source } else {
  $iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (!$iscc) { throw 'Install Inno Setup 6 or add ISCC.exe to PATH.' }
& $iscc 'packaging\windows\Tankobon.iss'; Check-Native
Get-FileHash 'release\Void.cbz_Setup_1.0.0_x64.exe' -Algorithm SHA256
