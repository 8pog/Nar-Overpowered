$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
function Invoke-CheckedPython {
    & python @args
    if ($LASTEXITCODE -ne 0) { throw "Python step failed" }
}
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
Invoke-CheckedPython -m pip install -r requirements.lock
Invoke-CheckedPython -m pip check
Invoke-CheckedPython -m ruff check src tests --select "E9,F63,F7,F82"
Invoke-CheckedPython -m pytest -q
Invoke-CheckedPython -m PyInstaller --clean --noconfirm installer/nar_overpowered.spec
$env:QT_QPA_PLATFORM = "windows"
$proc = Start-Process dist/NAR-Overpowered/NAR-Overpowered.exe -ArgumentList "--self-test" -WindowStyle Hidden -PassThru
if (!$proc.WaitForExit(30000) -or $proc.ExitCode -ne 0) {throw "Smoke test failed"}
Compress-Archive -Path dist/NAR-Overpowered -DestinationPath dist/NAR-Overpowered-Portable-x64.zip -Force
$iscc = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($iscc) { & $iscc.Source installer/nar_overpowered.iss } else { & "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" installer/nar_overpowered.iss }
if ($LASTEXITCODE -ne 0) {throw "Installer failed"}
git archive --format=zip --output=dist/NAR-Source.zip HEAD
if ($LASTEXITCODE -ne 0) {throw "Source archive failed"}
Get-ChildItem dist -File -Exclude SHA256SUMS.txt | ForEach-Object {
    "$((Get-FileHash $_.FullName).Hash.ToLower())  $($_.Name)"
} | Set-Content dist/SHA256SUMS.txt -Encoding ascii
