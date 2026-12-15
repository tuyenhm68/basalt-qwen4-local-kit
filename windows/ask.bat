<# :
@echo off
chcp 65001 >nul
setlocal
if "%~1"=="" (
    echo Cach dung:
    echo   .\ask.bat "Noi dung cau hoi cua ban"
    echo   .\ask.bat --notk "Cau hoi tat che do suy luan (reasoning off)"
    exit /b 1
)
set "ASK_ARGS=%*"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-Expression ([System.IO.File]::ReadAllText('%~f0', [System.Text.Encoding]::UTF8))"
endlocal
exit /b
#>

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Khớp với MY_API_KEY trong Start-Qwen4.bat (hoặc ghi đè qua biến môi trường ASK_KEY / ASK_URL)
$ApiKey = if ($env:ASK_KEY) { $env:ASK_KEY } else { "CHANGE-ME-BEFORE-LAN-USE" }
$Url    = if ($env:ASK_URL) { $env:ASK_URL } else { "http://localhost:8080/v1/chat/completions" }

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
    stream      = $true
}
if ($Reasoning) { $Body["reasoning_effort"] = $Reasoning }

$Json = $Body | ConvertTo-Json -Depth 10 -Compress

Add-Type -AssemblyName System.Net.Http
$Client = New-Object System.Net.Http.HttpClient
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
        $Err = $Res.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        Write-Host "[Loi HTTP $($Res.StatusCode)] $Err" -ForegroundColor Red
        exit 1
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
