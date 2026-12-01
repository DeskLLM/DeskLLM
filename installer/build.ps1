# Builds installer\output\DeskLLM-Setup-<version>.exe from the current DeskLLM.py.
# Needs Python 3.11 (py launcher) and Inno Setup 6.6 or newer.
# Run: powershell -ExecutionPolicy Bypass -File installer\build.ps1
$ErrorActionPreference = "Stop"

# Paths of the build machine end up in compiled files, so everything is built from a neutral folder.
# Only DeskLLM.py and assets are copied there: chats, models and venv can never get into the package.
$Build = "C:\dlb"
$Project = Split-Path $PSScriptRoot -Parent
$Src = Join-Path $Build "src"
$Python = Join-Path $Build "env\Scripts\python.exe"
$Dist = Join-Path $Build "dist\DeskLLM"

$Iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "Inno Setup was not found." }

$NewEnv = -not (Test-Path $Python)
if ($NewEnv) {
    & py -3.11 -m venv (Join-Path $Build "env")
    if ($LASTEXITCODE) { throw "Could not create the build environment." }
}
# Every build syncs the pinned versions, so a changed requirements file reaches an existing environment too
& $Python -m pip install --quiet --disable-pip-version-check -r "$PSScriptRoot\requirements-build.txt"
if ($LASTEXITCODE) { throw "Could not install the build requirements." }
# Speech recognition built with Vulkan so it runs on the graphics card (PyPI's wheel is processor only)
$Whisper = Get-ChildItem "$PSScriptRoot\wheels" -Filter "pywhispercpp-*.whl" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $Whisper) { throw "The Vulkan speech engine is missing: run installer\build-whisper-vulkan.ps1 first." }
& $Python -m pip install --quiet --disable-pip-version-check --no-deps --force-reinstall $Whisper.FullName
if ($LASTEXITCODE) { throw "Could not install the speech engine." }
# The app moved from PyQt5 to PySide6 and from Vosk to whisper.cpp; an older environment still has those
$ErrorActionPreference = "Continue"    # "not installed" warnings on stderr must not stop the build
& $Python -m pip uninstall --quiet --yes PyQt5 PyQt5-Qt5 PyQt5_sip vosk 2>$null
$ErrorActionPreference = "Stop"
if ($NewEnv) {
    # The Vulkan engine runs on NVIDIA, AMD and Intel cards and needs no CUDA install
    & $Python -m pip install --quiet --disable-pip-version-check --no-deps --only-binary ":all:" `
        --index-url "https://abetlen.github.io/llama-cpp-python/whl/vulkan/" "llama-cpp-python==0.3.36"
    if ($LASTEXITCODE) { throw "Could not install the Vulkan engine." }
}

Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $Src, (Join-Path $Build "dist"), (Join-Path $Build "work")
New-Item -ItemType Directory -Force $Src | Out-Null
Copy-Item "$Project\DeskLLM.py", "$PSScriptRoot\DeskLLM.spec", "$PSScriptRoot\version_info.txt" $Src
Copy-Item -Recurse "$Project\assets" $Src

Push-Location $Src
try {
    & $Python -m PyInstaller --noconfirm --clean --log-level WARN `
        --distpath (Join-Path $Build "dist") --workpath (Join-Path $Build "work") DeskLLM.spec
    if ($LASTEXITCODE) { throw "PyInstaller failed." }
} finally {
    Pop-Location
}

# The app looks for assets next to DeskLLM.exe
Copy-Item -Recurse "$Project\assets" $Dist
# The licenses travel with every installed copy (GPL-3.0 and the Lucide ISC notice ask for this)
Copy-Item "$Project\LICENSE", "$Project\THIRD_PARTY_NOTICES.md" $Dist

& $Iscc "/DAppBuild=$Dist" "$PSScriptRoot\DeskLLM.iss"
if ($LASTEXITCODE) { throw "Inno Setup failed." }
Write-Host "Done: $PSScriptRoot\output"
