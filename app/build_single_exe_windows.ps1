# Build PC only: Windows x64, supported installed Python, internet for build dependencies.
# One-file output contains its own Python runtime, Pygame, Pillow and Tcl/Tk.
# No user state, build environment, or private local model files are packaged.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location -LiteralPath $root
function Assert-Exit([string]$Step) { if ($LASTEXITCODE -ne 0) { throw "$Step failed (exit $LASTEXITCODE)." } }
$python = $null
$probe = 'import sys; assert sys.version_info[:2] in [(3,11),(3,12),(3,13)] and sys.maxsize>2**32; print(sys.executable)'
if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    foreach ($version in @('-3.12','-3.11','-3.13')) {
        try { $found = & py.exe $version -c $probe 2>$null; if ($LASTEXITCODE -eq 0 -and $found) { $python = ($found | Select-Object -Last 1).Trim(); break } } catch {}
    }
}
if (-not $python -and (Get-Command python.exe -ErrorAction SilentlyContinue)) {
    try { $found = & python.exe -c $probe 2>$null; if ($LASTEXITCODE -eq 0 -and $found) { $python = ($found | Select-Object -Last 1).Trim() } } catch {}
}
if (-not $python) { throw 'The BUILD computer needs x64 Python 3.11, 3.12 or 3.13. End users do not need Python after the standalone EXE is built.' }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$out = Join-Path $root "single-exe-output\$stamp"
New-Item -ItemType Directory -Path $out -Force | Out-Null
$venv = Join-Path $out 'build-venv'
& $python -m venv $venv; Assert-Exit 'Virtual environment creation'
$buildPython = Join-Path $venv 'Scripts\python.exe'
& $buildPython -m pip install --disable-pip-version-check 'pygame==2.6.1' 'Pillow==11.3.0' 'PyInstaller==6.16.0'; Assert-Exit 'Installing pinned build dependencies'
& $buildPython -c 'import pygame,tkinter; from PIL import Image,ImageTk; import PyInstaller; print(PyInstaller.__version__)'; Assert-Exit 'Dependency probe'
& $buildPython -m unittest test_22813_lunar_focus test_22818_calm_focus test_22819_calendar test_22819_lunar_cycle test_22820_rest test_22821_afk test_22822_stable_afk test_22823_desktop_roam test_22824_return test_22825_homecoming test_22826_menace test_22827_release test_22828_silhouette test_22829_starter test_single_exe_profile test_22830_local_ai; Assert-Exit 'Focus and Divine Dismissal regression tests'
$dist = Join-Path $out 'dist'
$work = Join-Path $out 'work'
$argsList = @('-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--name','Virtual Khonshu','--icon',(Join-Path $root 'khonshu_app.ico'),'--distpath',$dist,'--workpath',$work,'--specpath',$out,'--version-file',(Join-Path $root 'windows_version_info.txt'),'--hidden-import','PIL.ImageTk','--hidden-import','tkinter','--hidden-import','khonshu_startup_smoke')
# Stage only explicit runtime assets from the verified clean source manifest.
$stage = Join-Path $out 'public-assets'
New-Item -ItemType Directory -Path $stage -Force | Out-Null
$manifest = Get-Content -LiteralPath (Join-Path $root 'RELEASE_ASSETS.json') -Raw | ConvertFrom-Json
$seed = Get-Content -LiteralPath (Join-Path $root 'khonshu_state_seed.json') -Raw | ConvertFrom-Json
foreach ($key in @('devotion','discipline','annoyance','prayers','judgments','notifications','coffee_breaks','choices','chats','blessings')) {
    if ($seed.$key -ne 0) { throw "Nonzero seed counter: $key" }
}
foreach ($key in @('chat_history','chat_summary','memory_notes')) { if (@($seed.$key).Count -ne 0) { throw "Nonempty seed: $key" } }
$seedKeys = @('app_version','devotion','discipline','annoyance','prayers','judgments','notifications','coffee_breaks','choices','chats','blessings','chat_history','chat_summary','memory_notes','pet_divine_temper')
foreach ($prop in $seed.PSObject.Properties.Name) { if ($prop -notin $seedKeys) { throw "Unexpected seed property: $prop" } }
foreach ($rel in $manifest) {
    if ($rel -match '(^|/)(\.\.|khonshu_state\.json|[^/]+\.log)(/|$)' -or [IO.Path]::IsPathRooted($rel)) { throw "Unsafe manifest path: $rel" }
    $srcAsset = Join-Path $root $rel
    $dstAsset = Join-Path $stage $rel
    if (-not (Test-Path -LiteralPath $srcAsset -PathType Leaf)) { throw "Missing asset: $rel" }
    New-Item -ItemType Directory -Path (Split-Path -Parent $dstAsset) -Force | Out-Null
    Copy-Item -LiteralPath $srcAsset -Destination $dstAsset
}
foreach ($asset in (Get-ChildItem -LiteralPath $stage -File)) { $argsList += @('--add-data', ($asset.FullName + ';.')) }
foreach ($dir in @('cosmetics','animations')) { $argsList += @('--add-data', ((Join-Path $stage $dir) + ';' + $dir)) }
$argsList += (Join-Path $root 'virtual_khonshu_v225.py')
& $buildPython @argsList; Assert-Exit 'PyInstaller build'
$exe = Join-Path $dist 'Virtual Khonshu.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Packaged EXE missing.' }
# The PyInstaller extraction directory disappears at exit; persist test reports externally.
$reports = Join-Path $out 'reports'
New-Item -ItemType Directory -Path $reports -Force | Out-Null
$env:KHONSHU_BUILD_REPORT_DIR = $reports
$previousLocal = $env:LOCALAPPDATA
$previousSDLVideo = $env:SDL_VIDEODRIVER
$previousSDLAudio = $env:SDL_AUDIODRIVER
$env:LOCALAPPDATA = Join-Path $out 'isolated-smoke-profile'
try {
    foreach ($check in @(@{Flag='--smoke-test'; Report='khonshu_smoke_test.json'}, @{Flag='--startup-check'; Report='khonshu_startup_check.json'})) {
        $reportPath = Join-Path $reports $check.Report
        $test = Start-Process -FilePath $exe -ArgumentList $check.Flag -WorkingDirectory $dist -PassThru
        if (-not $test.WaitForExit(120000)) { Stop-Process -Id $test.Id -Force -ErrorAction SilentlyContinue; throw "Test timed out: $($check.Flag)" }
        if (-not (Test-Path -LiteralPath $reportPath)) { throw "Missing report: $($check.Report)" }
        $report = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
        if ($test.ExitCode -ne 0 -or -not $report.ok) { Get-Content -LiteralPath $reportPath; throw "Test failed: $($check.Flag)" }
    }
    if (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA 'VirtualKhonshu/khonshu_state.json')) { throw 'Smoke tests unexpectedly created a live save.' }
} finally {
    $env:LOCALAPPDATA = $previousLocal
    $env:SDL_VIDEODRIVER = $previousSDLVideo
    $env:SDL_AUDIODRIVER = $previousSDLAudio
    Remove-Item Env:KHONSHU_BUILD_REPORT_DIR -ErrorAction SilentlyContinue
}
# Distribution consists of exactly one tested executable, not the build or test directories.
$release = Join-Path $out 'share'
New-Item -ItemType Directory -Path $release -Force | Out-Null
Copy-Item -LiteralPath $exe -Destination (Join-Path $release 'Virtual_Khonshu_2_28_30_Windows_x64.exe')
Write-Host "`nSingle-file executable ready: $release" -ForegroundColor Green
Write-Host 'Send only the EXE from share. No separate Python or DLLs. Local AI setup is optional inside the app.'
