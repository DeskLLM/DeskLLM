# Builds the speech recognition engine (pywhispercpp + whisper.cpp) with Vulkan, so the microphone runs on
# NVIDIA, AMD and Intel graphics cards. The wheel on PyPI runs on the processor only.
# Needs Visual Studio 2022 (C++ desktop workload) and the Vulkan SDK (https://vulkan.lunarg.com).
# Output: installer\wheels\pywhispercpp-<version>-cp311-cp311-win_amd64.whl (Vulkan inside); build.ps1 installs it.
# Run: powershell -ExecutionPolicy Bypass -File installer\build-whisper-vulkan.ps1
$ErrorActionPreference = "Stop"
$Version = "1.5.1"
# Short path: the Vulkan shader tool is built in deep subfolders and Windows paths stop at 260 characters
$Work = "C:\dlb\w"
$Out = Join-Path $PSScriptRoot "wheels"

$Sdk = Get-ChildItem "C:\VulkanSDK" -Directory -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -Last 1
if (-not $Sdk) { throw "Vulkan SDK was not found under C:\VulkanSDK." }
$VsWhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$Vs = & $VsWhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $Vs) { throw "Visual Studio with C++ tools was not found." }

Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $Work
New-Item -ItemType Directory -Force $Work, $Out | Out-Null
# The source release from PyPI, checked against the hash PyPI publishes
$Release = Invoke-RestMethod "https://pypi.org/pypi/pywhispercpp/$Version/json"
$Sdist = $Release.urls | Where-Object { $_.packagetype -eq "sdist" } | Select-Object -First 1
$Archive = Join-Path $Work $Sdist.filename
Invoke-WebRequest $Sdist.url -OutFile $Archive -UseBasicParsing
if ((Get-FileHash $Archive -Algorithm SHA256).Hash -ne $Sdist.digests.sha256) { throw "The source archive does not match PyPI." }
tar -xzf $Archive -C $Work
$Src = Join-Path $Work "p"
Rename-Item (Join-Path $Work "pywhispercpp-$Version") $Src

# setup.py hands every environment variable to CMake as -D<name>=<value>.
# Static libraries: whisper.cpp and its ggml go inside the .pyd, so they can never meet llama.cpp's ggml.dll.
# GGML_NATIVE off with AVX2: the engine must also run on processors other than the build machine's.
$Settings = @"
set CMAKE_GENERATOR=Ninja
set VULKAN_SDK=$($Sdk.FullName)
set PATH=$($Sdk.FullName)\Bin;%PATH%
set PYWHISPERCPP_VERSION=$Version
set GGML_VULKAN=1
set BUILD_SHARED_LIBS=OFF
set GGML_NATIVE=OFF
set GGML_AVX=ON
set GGML_AVX2=ON
set GGML_FMA=ON
set GGML_F16C=ON
set WHISPER_BUILD_TESTS=OFF
set WHISPER_BUILD_EXAMPLES=OFF
set CMAKE_BUILD_PARALLEL_LEVEL=$([Environment]::ProcessorCount)
"@
$Cmd = Join-Path $Work "build.cmd"
Set-Content -Encoding ASCII $Cmd @"
@echo off
call "$Vs\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
$Settings
cd /d "$Src"
py -3.11 -m pip wheel --no-deps --disable-pip-version-check -w "$Work\dist" . || exit /b 1
"@
cmd /c $Cmd
if ($LASTEXITCODE) { throw "The build failed." }
$Wheel = Get-ChildItem (Join-Path $Work "dist") -Filter "pywhispercpp-*.whl" | Select-Object -First 1
Copy-Item $Wheel.FullName $Out -Force
Write-Host "Done: $(Join-Path $Out $Wheel.Name)"
