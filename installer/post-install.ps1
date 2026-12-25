$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$log = Join-Path $PSScriptRoot 'setup.log'
$venv = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
$env:PIP_NO_INPUT = '1'
$script:partial = $false
Set-Content $log "FragForge $(Get-Date)" -Encoding UTF8

function Note([string]$message) {
    Add-Content $log $message -Encoding UTF8
}
function RunTool([string]$exe, [string[]]$options) {
    Note "$exe $options"
    $ErrorActionPreference = 'Continue'
    & $exe @options 2>&1 | ForEach-Object { Note "$_" }
    if ($LASTEXITCODE -ne 0) { throw "$exe exit code $LASTEXITCODE" }
}
function GetPython312 {
    $paths = @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
               "$env:ProgramFiles\Python312\python.exe",
               "$env:LOCALAPPDATA\Python\pythoncore-3.12-64\python.exe")
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        try { $paths += (& py.exe -3.12 -c 'import sys;print(sys.executable)' 2>$null) } catch {}
    }
    foreach ($path in $paths) {
        if ($path -and (Test-Path -LiteralPath $path)) {
            & $path -c 'import sys;sys.exit(0 if sys.version_info[:2]==(3,12) and sys.maxsize>2**32 else 1)'
            if ($LASTEXITCODE -eq 0) { return $path }
        }
    }
}
function HasWebView {
    foreach ($base in @("${env:ProgramFiles(x86)}", "$env:LOCALAPPDATA", "$env:ProgramFiles")) {
        if (Test-Path "$base\Microsoft\EdgeWebView\Application\*\msedgewebview2.exe") { return $true }
    }
    return $false
}
function InstallComponent([string]$id) {
    if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) { throw 'Install Microsoft App Installer (winget).' }
    RunTool 'winget.exe' @('install','-e','--id',$id,'--source','winget','--silent','--accept-package-agreements','--accept-source-agreements','--disable-interactivity')
    $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
}
try {
    if (!(HasWebView)) { InstallComponent 'Microsoft.EdgeWebView2Runtime' }
    if (!(HasWebView)) { throw 'WebView2 Runtime missing' }
    $python = GetPython312
    if (!$python) { InstallComponent 'Python.Python.3.12'; $python = GetPython312 }
    if (!$python) { throw 'Python 3.12 x64 missing' }
    if (!(Get-Command ffmpeg.exe -ErrorAction SilentlyContinue) -or !(Get-Command ffprobe.exe -ErrorAction SilentlyContinue)) {
        InstallComponent 'Gyan.FFmpeg'
    }
    RunTool 'ffmpeg.exe' @('-version')
    RunTool 'ffprobe.exe' @('-version')
    foreach ($tool in @('git','deno','ollama')) {
        if (Get-Command "$tool.exe" -ErrorAction SilentlyContinue) { continue }
        if ($tool -eq 'deno' -and (Get-Command node.exe -ErrorAction SilentlyContinue)) { continue }
        try { InstallComponent (@{git='Git.Git';deno='DenoLand.Deno';ollama='Ollama.Ollama'}[$tool]) }
        catch { Note "$_"; $script:partial = $true }
    }
    RunTool $python @('-m','venv','.venv')
    $env:Path = "$(Split-Path $venv);$env:Path"
    RunTool $venv @('-m','pip','install','-r','backend\requirements.txt')
    if (Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue) {
        try { RunTool $venv @('-m','pip','install','-r','backend\requirements-nvidia.txt') }
        catch { Note "$_"; $script:partial = $true }
    }
    RunTool $venv @('-c','import fastapi, uvicorn, cv2, psutil, rich, numpy')
    try { RunTool $venv @('backend\cli.py','doctor','--download-models') }
    catch { Note "$_"; $script:partial = $true }
    if (Select-String -LiteralPath $log -Pattern 'download failed|not downloaded yet' -Quiet) { $script:partial = $true }
    Note "Finished $(Get-Date)"
    if ($script:partial) { exit 2 }
    exit 0
} catch {
    Note "$_"
    Note $_.ScriptStackTrace
    exit 1
}
