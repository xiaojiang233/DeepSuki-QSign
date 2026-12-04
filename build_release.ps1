$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$sevenZip = Join-Path $env:ProgramFiles '7-Zip'
foreach ($required in @('bin\qsign_worker.exe', "$sevenZip\7z.exe", "$sevenZip\7z.dll", "$sevenZip\License.txt")) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "Missing release dependency: $required" }
}
$python = if (Test-Path '.venv\Scripts\python.exe') { '.venv\Scripts\python.exe' } else { 'python' }
& $python -m PyInstaller --noconfirm --clean --name DeepSuki-QSign --onedir --console `
    --add-binary 'bin\qsign_worker.exe;bin' `
    --add-binary "$sevenZip\7z.exe;7zip" `
    --add-binary "$sevenZip\7z.dll;7zip" `
    --add-data "$sevenZip\License.txt;7zip" launcher.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
Copy-Item -LiteralPath 'README.md','LICENSE' -Destination 'dist\DeepSuki-QSign'
Write-Host 'Built dist\DeepSuki-QSign; package that directory as a ZIP.'
