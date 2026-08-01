param(
    [switch]$SkipInstaller,
    [string]$PythonPath
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$RequiredPythonVersion = "3.14.6"
$InnoCandidates = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
)
$InnoCompiler = $InnoCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

function Test-Python314 {
    param([string]$Candidate)
    if (-not $Candidate -or -not (Test-Path $Candidate)) { return $false }
    & $Candidate -c "import sys; raise SystemExit(0 if sys.version_info[:3] == (3, 14, 6) else 1)" 2>$null
    return $LASTEXITCODE -eq 0
}

function Resolve-Python314 {
    $candidates = @()
    if ($PythonPath) { $candidates += $PythonPath }
    if ($env:MILHACERTA_PYTHON) { $candidates += $env:MILHACERTA_PYTHON }
    $candidates += @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python314\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Python\pythoncore-3.14-64\python.exe"),
        "C:\Program Files\Python314\python.exe",
        "C:\Python314\python.exe"
    )

    foreach ($candidate in $candidates) {
        if (Test-Python314 $candidate) { return $candidate }
    }

    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        $resolved = & py -3.14 -c "import sys; print(sys.executable if sys.version_info[:3] == (3, 14, 6) else '')" 2>$null
        if ($LASTEXITCODE -eq 0 -and $resolved -and (Test-Python314 $resolved.Trim())) {
            return $resolved.Trim()
        }
    }
    return $null
}

$Python = Resolve-Python314

if (-not $Python) {
    throw "Python $RequiredPythonVersion nao encontrado. Instale Python.Python.3.14 e rode novamente, ou informe -PythonPath / defina MILHACERTA_PYTHON."
}

& $Python -c "import sys; print(f'Build com Python {sys.version.split()[0]} em {sys.executable}')"
if ($LASTEXITCODE -ne 0) { throw "Falha ao validar Python $RequiredPythonVersion." }

& $Python -c "import flask, PyInstaller, playwright"
if ($LASTEXITCODE -ne 0) {
    & $Python -m pip install --disable-pip-version-check -r (Join-Path $ProjectRoot "requirements-build.txt")
    if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependencias de build." }
}

$previousPlaywrightBrowsersPath = $env:PLAYWRIGHT_BROWSERS_PATH
$env:PLAYWRIGHT_BROWSERS_PATH = "0"
& $Python -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar Chromium do Playwright para o bot." }

$TempBuildRoot = Join-Path ([System.IO.Path]::GetTempPath()) "MilhaCerta-PyInstaller"
$TempWorkPath = Join-Path $TempBuildRoot "work"
$TempDistPath = Join-Path $TempBuildRoot "dist"
$TempAppDist = Join-Path $TempDistPath "MilhaCerta"
$ProjectDistParent = Join-Path $ProjectRoot "dist"
$ProjectAppDist = Join-Path $ProjectDistParent "MilhaCerta"
if (Test-Path $TempBuildRoot) {
    Remove-Item -LiteralPath $TempBuildRoot -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $TempBuildRoot,$ProjectDistParent | Out-Null

Push-Location $ProjectRoot
try {
    & $Python -m PyInstaller `
        --noconfirm `
        --clean `
        --onedir `
        --windowed `
        --name MilhaCerta `
        --workpath $TempWorkPath `
        --distpath $TempDistPath `
        --add-data "templates;templates" `
        --add-data "static;static" `
        --add-data "data;data" `
        --collect-all flask `
        --collect-all playwright `
        desktop.py
    if ($LASTEXITCODE -ne 0) { throw "Falha ao gerar o executavel." }

    if (Test-Path $ProjectAppDist) {
        Remove-Item -LiteralPath $ProjectAppDist -Recurse -Force
    }
    Copy-Item -LiteralPath $TempAppDist -Destination $ProjectDistParent -Recurse -Force
    Copy-Item README.md,CONHECIMENTO.md,FONTES_ESTUDO.md -Destination $ProjectAppDist -Force
    if (Test-Path (Join-Path $ProjectRoot "apiserp")) {
        Copy-Item (Join-Path $ProjectRoot "apiserp") -Destination (Join-Path $ProjectAppDist "apiserp") -Force
    }

    if (-not $SkipInstaller) {
        if (-not $InnoCompiler) {
            throw "Inno Setup nao encontrado. Instale com: winget install JRSoftware.InnoSetup"
        }
        & $InnoCompiler (Join-Path $ProjectRoot "installer.iss")
        if ($LASTEXITCODE -ne 0) { throw "Falha ao gerar o instalador." }

        $InstallerPath = Join-Path $ProjectRoot "installer-output\MilhaCerta-Setup-26.0.0.exe"
        if ($env:MILHACERTA_SIGNTOOL -and $env:MILHACERTA_SIGN_ARGS) {
            if (-not (Test-Path $env:MILHACERTA_SIGNTOOL)) {
                throw "MILHACERTA_SIGNTOOL aponta para um arquivo inexistente."
            }
            $SignArgs = $env:MILHACERTA_SIGN_ARGS -split " "
            & $env:MILHACERTA_SIGNTOOL @SignArgs $InstallerPath
            if ($LASTEXITCODE -ne 0) { throw "Falha ao assinar o instalador." }
        }
    }
} finally {
    Pop-Location
    $env:PLAYWRIGHT_BROWSERS_PATH = $previousPlaywrightBrowsersPath
    if (Test-Path $TempBuildRoot) {
        Remove-Item -LiteralPath $TempBuildRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
