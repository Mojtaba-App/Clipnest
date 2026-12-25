# Build the Windows installer. Run this on Windows after Inno Setup is installed.
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = "python" }
& $Python packaging\build.py windows
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$Iss = Join-Path $Root "packaging\.build\windows\clipnest.iss"
if (Get-Command iscc -ErrorAction SilentlyContinue) {
    & iscc $Iss
} else {
    Write-Host "Frozen app is ready. Install Inno Setup, then run: iscc $Iss"
}
