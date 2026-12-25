# The installer consumes stdout. -WatchPid displays the same status for a running installation.
param([string]$AppDir = $PSScriptRoot, [int]$WatchPid)
$ErrorActionPreference = 'Stop'
$log = Join-Path $AppDir 'setup.log'
$clock = [Diagnostics.Stopwatch]::StartNew()
$script:step = 1
$script:title = 'Komponentlar tekshirilmoqda'
$script:detail = 'Tayyorlanmoqda'
$script:url = ''
$script:component = ''
$script:percent = -1
$script:offset = 0
$script:decoder = ''
function Set-Stage([int]$step, [string]$title) {
    $script:step = $step
    $script:title = $title
    $script:detail = 'Bajarilmoqda'
    $script:url = ''
    $script:component = ''
    $script:percent = -1
}
function Read-InstallLine([string]$line) {
    $line = $line.Trim().TrimStart([char]0xfeff)
    if ($line -match '^winget\.exe install .*?--id ([\w.-]+)') {
        $id = $Matches[1]
        Set-Stage 2 "$id tayyorlanmoqda"
        $script:component = $id
    } elseif ($line -match '^Downloading (https?://\S+)' -and $script:component) {
        $script:url = $Matches[1]
        $script:detail = 'Yuklanmoqda'
    } elseif ($script:component -and $line -match 'hash verified|Starting package install|Successfully installed') {
        $script:url = ''
        $script:percent = -1
        $script:detail = "Windows $($script:component) paketini sozlamoqda"
    } elseif ($line -match 'python\.exe --version$') {
        Set-Stage 1 'Python tekshirilmoqda'
    } elseif ($line -match '^ff(mpeg|probe)\.exe -version$') {
        Set-Stage 2 'FFmpeg tekshirilmoqda'
    } elseif ($line -match 'python\.exe -m venv ') {
        Set-Stage 3 'Python muhiti yaratilmoqda'
    } elseif ($line -match 'python\.exe -m pip install .*requirements-nvidia') {
        Set-Stage 5 'NVIDIA paketlari oʻrnatilmoqda'
    } elseif ($line -match 'python\.exe -m pip install ') {
        Set-Stage 4 'Python paketlari oʻrnatilmoqda'
    } elseif ($line -match 'python\.exe -c import ') {
        Set-Stage 6 'Oʻrnatilgan paketlar tekshirilmoqda'
    } elseif ($line -match 'cli\.py doctor --download-models') {
        Set-Stage 7 'AI modellari va qurilmalar tekshirilmoqda'
    } elseif ($line -match '^Progress (\d+) of (\d+)' -and $script:step -in 4,5) {
        $done = [double]$Matches[1]
        $total = [double]$Matches[2]
        if ($total -gt 0) {
            $script:percent = [Math]::Min(100,[int][Math]::Floor(100*$done/$total))
            $script:detail = 'Paket fayli: {0:N1} / {1:N1} MB' -f ($done/1e6),($total/1e6)
        }
    } elseif ($line -match '^FFMODEL (\d{1,3}) (.+)$') {
        $script:percent = [Math]::Min(100,[int]$Matches[1])
        $script:detail = "Model fayli: $($Matches[2])"
    } elseif ($line -match '^Finished ') {
        Set-Stage 8 'Yakunlanmoqda'
    } elseif ($line -match '^(Collecting |Downloading |Using cached |Installing collected packages|Loading LLM |Ready!)') {
        $script:percent = -1
        $script:detail = ($line -replace 'https?://\S+', '').Substring(0,[Math]::Min(82,($line -replace 'https?://\S+', '').Length))
    }
}
function Update-Status {
    if (Test-Path -LiteralPath $log) {
        $stream = $null
        try {
            $stream = [IO.File]::Open($log,'Open','Read','ReadWrite')
            if ($stream.Length -lt $script:offset) { $script:offset = 0; $script:decoder = '' }
            $stream.Position = $script:offset
            $reader = [IO.StreamReader]::new($stream,[Text.Encoding]::UTF8)
            $lines = (($script:decoder + $reader.ReadToEnd()) -split "\n")
            $script:offset = $stream.Position
            $script:decoder = $lines[-1]
            for ($i=0; $i -lt $lines.Count-1; $i++) { Read-InstallLine $lines[$i] }
        } catch [IO.IOException] {} finally { if ($stream) { $stream.Dispose() } }
    }
    if ($script:url) {
        try {
            $job = Get-DeliveryOptimizationStatus -ErrorAction Stop | Where-Object SourceURL -eq $script:url | Select-Object -First 1
            if ($job -and $job.FileSize -gt 0) {
                $script:percent = [Math]::Min(100,[int][Math]::Floor(100.0*$job.TotalBytesDownloaded/$job.FileSize))
                $script:detail = '{0:N0} / {1:N0} MB' -f ($job.TotalBytesDownloaded/1e6),($job.FileSize/1e6)
            }
        } catch {}
    }
    $elapsed = '{0:00}:{1:00}' -f [int][Math]::Floor($clock.Elapsed.TotalMinutes),$clock.Elapsed.Seconds
    $label = "$($script:step)/8   $($script:title)"
    $status = "$($script:detail)   |   $elapsed"
    if ($script:percent -ge 0) { $status = "$($script:percent)%   |   $status" }
    if ($WatchPid) {
        $heading.Text = $label
        $caption.Text = $status
        if ($script:percent -lt 0) { $bar.Style = 'Marquee' }
        else { $bar.Style = 'Continuous'; $bar.Value = $script:percent }
    } else {
        # Tab-separated fields. Only short, single-line messages reach the wizard.
        [Console]::WriteLine(("FFPROGRESS" + [char]9 + $script:percent + [char]9 + $label + [char]9 + $status))
        [Console]::Out.Flush()
    }
}
if ($WatchPid) {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    [Windows.Forms.Application]::EnableVisualStyles()
    $form = [Windows.Forms.Form]::new()
    $form.Text = 'FragForge — oʻrnatish jarayoni'
    $form.StartPosition = 'CenterScreen'
    $form.ClientSize = [Drawing.Size]::new(540,132)
    $form.Font = [Drawing.Font]::new('Segoe UI',10)
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $heading = [Windows.Forms.Label]::new()
    $heading.SetBounds(18,14,508,28)
    $bar = [Windows.Forms.ProgressBar]::new()
    $bar.SetBounds(18,49,504,18)
    $caption = [Windows.Forms.Label]::new()
    $caption.SetBounds(18,80,504,46)
    $form.Controls.AddRange(@($heading,$bar,$caption))
    $worker = Get-Process -Id $WatchPid
    $timer = [Windows.Forms.Timer]::new()
    $timer.Interval = 1500
    $timer.Add_Tick({ if ($worker.HasExited) { $form.Close() } else { Update-Status } })
    $form.Add_Shown({ Update-Status; $timer.Start(); $form.Activate() })
    try { [void]$form.ShowDialog() } finally { $timer.Dispose(); $form.Dispose() }
} else {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    # Begin each run with a fresh journal before the first poll.
    [IO.File]::WriteAllText($log,'')
    $worker = Start-Process -FilePath "$PSHOME\powershell.exe" -ArgumentList ('-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "'+(Join-Path $AppDir 'post-install.ps1')+'"') -WorkingDirectory $AppDir -WindowStyle Hidden -PassThru
    do { Update-Status } until ($worker.WaitForExit(1000))
    Update-Status
    exit $worker.ExitCode
}
