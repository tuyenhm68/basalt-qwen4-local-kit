<# :
@echo off
chcp 65001 >nul
setlocal DisableDelayedExpansion
set "ASK_FILE=%~f0"
if "%~1"=="" (
    echo Cach dung:
    echo   .\ask.bat "Noi dung cau hoi cua ban"
    echo   .\ask.bat --notk "Cau hoi tat che do suy luan (reasoning off)"
    exit /b 1
)
set "ASK_ARGS=%*"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-Expression ([System.IO.File]::ReadAllText($env:ASK_FILE, [System.Text.Encoding]::UTF8))"
endlocal & exit /b %errorlevel%
#>

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Read literal launcher settings without executing the batch file.
$Settings = @{}
$Folder = [IO.FileInfo]::new($env:ASK_FILE).Directory
$Root = $Folder.FullName
if ($Folder.Name -in 'windows', 'kit' -and $Folder.Parent) {
    $Root = $Folder.Parent.FullName
}
foreach ($Name in 'kit\Start-Qwen4.bat', 'Start-Qwen4.bat', 'run_qwen.bat') {
    $Launcher = Join-Path $Root $Name
    if (Test-Path -LiteralPath $Launcher) {
        foreach ($Line in [IO.File]::ReadAllLines($Launcher)) {
            if ($Line -match '^\s*set\s+"(MY_API_KEY|PORT)=(.*)"\s*$') {
                $Settings[$Matches[1]] = $Matches[2]
            }
        }
        break
    }
}
$Port = if ($Settings.PORT) { $Settings.PORT } else { '8080' }
$Url = if ($env:ASK_URL) { $env:ASK_URL } else { "http://localhost:$Port/v1/chat/completions" }
$ApiKey = if ($env:ASK_KEY) { $env:ASK_KEY } elseif (([uri]$Url).IsLoopback) {
    if ($env:MY_API_KEY) { $env:MY_API_KEY } else { $Settings.MY_API_KEY }
}
if (-not $ApiKey) {
    if (([uri]$Url).IsLoopback) {
        [Console]::Error.WriteLine('Thieu API key. Kiem tra kit\Start-Qwen4.bat hoac chay install.bat o thu muc goc.')
    } else {
        [Console]::Error.WriteLine('Thieu API key. Hay dat ASK_KEY cho server nay.')
    }
    exit 1
}

$Raw = $env:ASK_ARGS.Trim()
$Reasoning = ""

if ($Raw -match '^--notk\s+(.*)$') {
    $Reasoning = "off"
    $Raw = $Matches[1].Trim()
}

if ($Raw.Length -ge 2 -and $Raw.StartsWith('"') -and $Raw.EndsWith('"')) {
    $Raw = $Raw.Substring(1, $Raw.Length - 2)
}

$Body = @{
    messages    = @( @{ role = "user"; content = $Raw } )
    temperature = 0.6
    max_tokens  = 16384
    stream      = ($env:ASK_STREAM -ne '0')
}
if ($Reasoning) { $Body["reasoning_effort"] = $Reasoning }

$Json = $Body | ConvertTo-Json -Depth 10 -Compress

Add-Type -AssemblyName System.Net.Http
$Handler = New-Object System.Net.Http.HttpClientHandler
$Handler.AllowAutoRedirect = $false
$Client = New-Object System.Net.Http.HttpClient($Handler)
$Client.Timeout = [TimeSpan]::FromMinutes(30)

$Req = New-Object System.Net.Http.HttpRequestMessage([System.Net.Http.HttpMethod]::Post, $Url)
if ($ApiKey) {
    $Req.Headers.Add("Authorization", "Bearer $ApiKey")
}
$Req.Content = New-Object System.Net.Http.StringContent($Json, [System.Text.Encoding]::UTF8, "application/json")
$Sw = [System.Diagnostics.Stopwatch]::StartNew()

try {
    $Res = $Client.SendAsync($Req, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    if (-not $Res.IsSuccessStatusCode) {
        if ([int]$Res.StatusCode -in 401,403) {
            Write-Host "HTTP $([int]$Res.StatusCode): Kiem tra ASK_KEY va API key cua server." -ForegroundColor Red
            exit 1
        }
        $Err = $Res.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        Write-Host "[Loi HTTP $($Res.StatusCode)] $Err" -ForegroundColor Red
        exit 1
    }

    if (!$Body.stream) {
        $Answer = $Res.Content.ReadAsStringAsync().GetAwaiter().GetResult() | ConvertFrom-Json
        $Message = $Answer.choices[0].message
        if ($Message.reasoning_content) { Write-Host $Message.reasoning_content -ForegroundColor DarkGray }
        Write-Host $Message.content
        exit 0
    }
    $Reader = New-Object System.IO.StreamReader($Res.Content.ReadAsStreamAsync().GetAwaiter().GetResult(), [System.Text.Encoding]::UTF8)
    $Count = 0; $InThink = $false; $Ttft = $null; $UsageTok = $null
    Write-Host ""

    while (-not $Reader.EndOfStream) {
        $Line = $Reader.ReadLine()
        if (-not $Line -or -not $Line.StartsWith("data: ")) { continue }
        $ChunkStr = $Line.Substring(6).Trim()
        if ($ChunkStr -eq "[DONE]") { break }

        try {
            $Obj = $ChunkStr | ConvertFrom-Json
            $Delta = $Obj.choices[0].delta

            if ($Delta.reasoning_content) {
                if (-not $Ttft) { $Ttft = $Sw.Elapsed.TotalSeconds }
                if (-not $InThink) {
                    Write-Host "[Thinking] " -ForegroundColor DarkGray -NoNewline
                    $InThink = $true
                }
                Write-Host $Delta.reasoning_content -ForegroundColor DarkGray -NoNewline
                $Count++
            }

            if ($Delta.content) {
                if (-not $Ttft) { $Ttft = $Sw.Elapsed.TotalSeconds }
                if ($InThink) {
                    Write-Host "`n`n" -NoNewline
                    $InThink = $false
                }
                Write-Host $Delta.content -NoNewline
                $Count++
            }

            if ($Obj.usage -and $Obj.usage.completion_tokens) {
                $UsageTok = $Obj.usage.completion_tokens
            }
        } catch {}
    }

    $Sw.Stop()
    $Reader.Close()

    $Total = $Sw.Elapsed.TotalSeconds
    $GenTime = if ($Ttft) { $Total - $Ttft } else { $Total }
    $Tokens = if ($UsageTok) { $UsageTok } else { $Count }
    $Tps = if ($GenTime -gt 0.05) { [math]::Round($Tokens / $GenTime, 1) } else { 0 }
    $TtftMs = if ($Ttft) { [math]::Round($Ttft * 1000, 0) } else { 0 }

    Write-Host "`n`n--- ~$Tokens tokens | TTFT: ${TtftMs}ms | Tong: $([math]::Round($Total, 2))s | Toc do decode: ~$Tps tok/s ---" -ForegroundColor Cyan
}
finally {
    $Client.Dispose()
}
