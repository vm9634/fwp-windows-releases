# Build complete self-contained native Windows FWP-ERPNext-Setup-0.6.9.exe
# Zero secrets, zero hardcoded drive paths, zero Docker/WSL/Linux VM.

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Stage = Join-Path $PSScriptRoot "stage"
$Dist = Join-Path $PSScriptRoot "dist"
$BuildTmp = Join-Path $PSScriptRoot "pyi_build"
$Version = "0.6.9"

Write-Host "=== [1/5] Clean previous stage & dist ==="
foreach ($d in @($Stage, $Dist, $BuildTmp)) {
    if (Test-Path $d) { Remove-Item $d -Recurse -Force }
}
New-Item -ItemType Directory -Force -Path $Stage, $Dist, $BuildTmp | Out-Null

Write-Host "=== [2/5] Compile native FWP-Control-Center.exe (PyInstaller --onefile --noconsole) ==="
$IconPath = Join-Path $PSScriptRoot "erpnext.ico"
& python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --noconsole `
    --icon $IconPath `
    --name "FWP-Control-Center" `
    --paths $Root `
    --distpath $Stage `
    --workpath $BuildTmp `
    --specpath $BuildTmp `
    (Join-Path $Root "src\fwp\control_center.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed (exit $LASTEXITCODE)" }

function Copy-Filtered([string]$Src, [string]$Dst, [string[]]$ExcludeDirs = @(), [string[]]$ExcludeFiles = @()) {
    $argsList = @($Src, $Dst, "/E", "/MT:8", "/NFL", "/NDL", "/NJH", "/NJS", "/NC", "/NS", "/R:1", "/W:1")
    if ($ExcludeDirs.Count -gt 0) { $argsList += "/XD"; $argsList += $ExcludeDirs }
    if ($ExcludeFiles.Count -gt 0) { $argsList += "/XF"; $argsList += $ExcludeFiles }
    & robocopy @argsList | Out-Null
    # robocopy exit codes 0..7 mean success
    if ($LASTEXITCODE -ge 8) { throw "robocopy failed ($LASTEXITCODE): $Src -> $Dst" }
    $global:LASTEXITCODE = 0
}

Write-Host "=== [3/5] Stage portable runtime, upstream Frappe/ERPNext, assets & adapters ==="
Copy-Filtered (Join-Path $Root "compatibility") (Join-Path $Stage "compatibility") @("__pycache__") @("*.pyc")
Copy-Filtered (Join-Path $Root "src") (Join-Path $Stage "src") @("__pycache__") @("*.pyc")

# Portable Python 3.11 interpreter
$PySrc = Get-ChildItem (Join-Path $Root "runtime\python") -Directory -Filter "cpython-3.11*" | Select-Object -First 1
if (-not $PySrc) { throw "Portable Python 3.11 directory not found under runtime\python" }
Copy-Filtered $PySrc.FullName (Join-Path $Stage "runtime\python") @("__pycache__", "test", "tests") @("*.pyc")

# Portable site-packages (exclude editable .pth files referencing dev drive!)
Copy-Filtered (Join-Path $Root "runtime\venv311\Lib\site-packages") (Join-Path $Stage "runtime\site-packages") @("__pycache__", "pip", "pip-*", "*editable*") @("*.pyc", "__editable__*", "direct_url.json")

# MariaDB 11.8 LTS + Redis 8.12.2 + Node.js runtime
$MariaSrc = Get-ChildItem (Join-Path $Root "runtime\mariadb") -Directory -Filter "mariadb-*" | Select-Object -First 1
if (-not $MariaSrc) { throw "MariaDB directory not found under runtime\mariadb" }
Copy-Filtered $MariaSrc.FullName (Join-Path $Stage "runtime\mariadb") @("include", "debug") @("*.pdb")

$RedisSrc = Get-ChildItem (Join-Path $Root "runtime\redis8") -Directory | Select-Object -First 1
if (-not $RedisSrc) { throw "Redis 8 directory not found under runtime\redis8" }
Copy-Filtered $RedisSrc.FullName (Join-Path $Stage "runtime\redis8") @() @("*.pdb")

New-Item -ItemType Directory -Force -Path (Join-Path $Stage "runtime\node") | Out-Null
Copy-Item "C:\Program Files\nodejs\node.exe" (Join-Path $Stage "runtime\node\node.exe") -Force

# Optional bundled VC++ 2015-2022 x64 redistributable for freshly formatted PCs/Servers
$VcSrc = Join-Path $Root "runtime\vcredist\vc_redist.x64.exe"
if (Test-Path $VcSrc) {
    $VcDstDir = Join-Path $Stage "runtime\vcredist"
    New-Item -ItemType Directory -Force -Path $VcDstDir | Out-Null
    Copy-Item $VcSrc (Join-Path $VcDstDir "vc_redist.x64.exe") -Force
}

# Untouched upstream Frappe + ERPNext (exclude .git, tests, caches; keep prebuilt dist + frappe node_modules for realtime Socket.IO)
Copy-Filtered (Join-Path $Root "upstream\frappe") (Join-Path $Stage "upstream\frappe") @(".git", ".github", "__pycache__", "cypress") @("*.pyc")
Copy-Filtered (Join-Path $Root "upstream\erpnext") (Join-Path $Stage "upstream\erpnext") @(".git", ".github", "__pycache__", "cypress", "node_modules") @("*.pyc")

# Bundled India Business Edition & optional apps (India Compliance, Payments, Lending, HRMS, EXIM) + FWP Simple UI overlay
foreach ($optApp in @("india_compliance", "payments", "lending", "hrms", "exim")) {
    $optSrc = Join-Path $Root "upstream\$optApp"
    if (Test-Path $optSrc) {
        Copy-Filtered $optSrc (Join-Path $Stage "upstream\$optApp") @(".git", ".github", "__pycache__", "cypress", "node_modules", "frontend", "roster") @("*.pyc")
    }
}
$SimpleUiSrc = Join-Path $Root "fwp_simple_ui"
if (Test-Path $SimpleUiSrc) {
    Copy-Filtered $SimpleUiSrc (Join-Path $Stage "fwp_simple_ui") @("__pycache__") @("*.pyc")
}

# Clean prebuilt LTR/RTL asset manifests
$ManifestDst = Join-Path $Stage "assets-manifest"
New-Item -ItemType Directory -Force -Path $ManifestDst | Out-Null
Copy-Item (Join-Path $Root "sites\assets\assets.json") (Join-Path $ManifestDst "assets.json") -Force
Copy-Item (Join-Path $Root "sites\assets\assets-rtl.json") (Join-Path $ManifestDst "assets-rtl.json") -Force
Copy-Item (Join-Path $PSScriptRoot "erpnext.ico") (Join-Path $ManifestDst "erpnext.ico") -Force

# Remove any leftover dev editable .pth lines pointing at the build machine
Get-ChildItem (Join-Path $Stage "runtime\site-packages") -Filter "*.pth" -File | ForEach-Object {
    $txt = Get-Content $_.FullName -Raw -ErrorAction SilentlyContinue
    if ($txt -match "erpnext-for-windows|fwp-windows-platform") {
        Remove-Item $_.FullName -Force
    }
}

Write-Host "=== [4/5] Strict ZERO-SECRETS & Personal Data Safety Scan ==="
$Forbidden = @("*.secret", "fwp_settings.json", "data_root.txt", "backups_root.txt", "logs_root.txt", "GIT.txt", "Cloud_flare.txt", ".env", ".dev.vars", "secrets.json", "credentials.json", "*.p12", "*.pfx", "site_config.json", "mariadb-data")
foreach ($pat in $Forbidden) {
    $hits = Get-ChildItem $Stage -Recurse -Force -Filter $pat -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch "node_modules|tests|test_" }
    if ($hits) {
        $list = ($hits | Select-Object -ExpandProperty FullName) -join "`n"
        throw "SECRET/DATA LEAK BLOCKED IN STAGE:`n$list"
    }
}
Write-Host "ZERO_SECRETS_SCAN: PASS"

Write-Host "=== [5/5] Compile Inno Setup Installer FWP-ERPNext-Setup-$Version.exe ==="
$Iscc = @("C:\Program Files (x86)\Inno Setup 6\ISCC.exe", "C:\Program Files\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "Inno Setup 6 ISCC.exe not found" }
& $Iscc (Join-Path $PSScriptRoot "fwp_installer.iss")
if ($LASTEXITCODE -ne 0) { throw "ISCC failed (exit $LASTEXITCODE)" }

# Clean build temp folder
Remove-Item $BuildTmp -Recurse -Force -ErrorAction SilentlyContinue

$SetupExe = Join-Path $Dist "FWP-ERPNext-Setup-$Version.exe"
$SizeMB = [math]::Round((Get-Item $SetupExe).Length / 1MB, 1)
Write-Host "BUILD_COMPLETE: $SetupExe ($SizeMB MB)"
