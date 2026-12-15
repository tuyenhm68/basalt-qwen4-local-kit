[CmdletBinding()]
param(
    [switch]$CheckOnly,
    [switch]$SyncOnly,
    [string]$ConfigPath,
    [string]$StrataExe = (Join-Path $env:LOCALAPPDATA 'Programs\Strata\strata-desktop.exe'),
    [ValidateRange(1,30)][int]$TimeoutSeconds = 4
)
$ErrorActionPreference = 'Stop'

if (!$ConfigPath) {
    $root = if ($env:STRATA_HOME) { $env:STRATA_HOME } else { Join-Path $HOME '.strata' }
    $ConfigPath = Join-Path $root 'data\model-providers.json'
}

function Sync-BasaltContext {
    param([string]$Path, [bool]$Preview)
    if (!(Test-Path -LiteralPath $Path -PathType Leaf)) { return 'No provider configuration' }
    $raw = [IO.File]::ReadAllText($Path)
    if (!$raw.TrimStart().StartsWith('[')) { throw 'Unexpected configuration format' }
    $providers = (ConvertFrom-Json -InputObject ('{"items":' + $raw + '}')).items
    $changes = 0
    Add-Type -AssemblyName System.Net.Http
    $handler = [Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect = $false
    $handler.UseCookies = $false
    $handler.UseProxy = $false
    $client = [Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds($TimeoutSeconds)
    $client.MaxResponseContentBufferSize = 2MB
    try {
        $jobs = foreach ($p in $providers) {
            if ($p.kind -ne 'custom' -or $p.name -notmatch '^basalt(?:$|[-_. ])') { continue }
            try {
                $uri = [uri]($p.baseUrl.TrimEnd('/') + '/models')
                if ($uri.Scheme -notin 'http','https' -or $uri.UserInfo -or $uri.Query -or $uri.Fragment) { continue }
                $req = [Net.Http.HttpRequestMessage]::new([Net.Http.HttpMethod]::Get, $uri)
                if ($p.protocol -eq 'anthropic') {
                    $req.Headers.Add('anthropic-version','2023-06-01')
                    if ($p.apiKey) { $req.Headers.Add('x-api-key',[string]$p.apiKey) }
                } elseif ($p.apiKey) {
                    $req.Headers.Authorization = [Net.Http.Headers.AuthenticationHeaderValue]::new('Bearer',$p.apiKey)
                }
                [pscustomobject]@{ Provider=$p; Task=$client.SendAsync($req); Request=$req }
            } catch { "Invalid endpoint" | Write-Verbose }
        }
        foreach ($job in $jobs) {
            $p = $job.Provider
            $label = $p.name -replace '[^a-zA-Z0-9._ -]', '_'
            $response = $null
            try {
                $response = $job.Task.GetAwaiter().GetResult()
                if (!$response.IsSuccessStatusCode) { "$label HTTP $([int]$response.StatusCode), unchanged"; continue }
                $body = ConvertFrom-Json -InputObject ($response.Content.ReadAsStringAsync().GetAwaiter().GetResult())
                foreach ($m in $p.models) {
                    $rows = @($body.data | Where-Object { $_.id -ceq $m.id })
                    if (!$m.id -or $rows.Count -ne 1) { "$label model not matched, unchanged"; continue }
                    $row = $rows[0]
                    $limit = 0
                    foreach ($v in @($row.context_length,$row.meta.n_ctx,$row.max_model_len,$row.max_context_length)) {
                        if ([int]::TryParse([string]$v,[ref]$limit) -and $limit -gt 0) { break }
                        $limit = 0
                    }
                    if (!$limit) { "$label no context reported, unchanged"; continue }
                    if ($m.contextMax -eq $limit) { "$label $limit unchanged"; continue }
                    "$label $($m.contextMax) -> $limit"
                    $m | Add-Member -NotePropertyName contextMax -NotePropertyValue $limit -Force
                    $changes++
                }
            } catch { "$label unavailable or invalid response, unchanged" }
            finally {
                if ($response) { $response.Dispose() }
                $job.Request.Dispose()
            }
        }
    } finally { $client.Dispose() }
    if ($Preview -or !$changes) { return }
    $json = ConvertTo-Json -InputObject $providers -Depth 100
    $temp = "$Path.$([guid]::NewGuid()).tmp"
    try {
        [IO.File]::Create($temp).Dispose()
        if ($PSVersionTable.PSVersion.Major -lt 6) {
            [IO.File]::SetAccessControl($temp,[IO.File]::GetAccessControl($Path))
        } else {
            Set-Acl -LiteralPath $temp -AclObject (Get-Acl -LiteralPath $Path)
        }
        [IO.File]::WriteAllText($temp,$json,[Text.UTF8Encoding]::new($false))
        if ([IO.File]::ReadAllText($Path) -cne $raw) { throw 'Settings changed during sync' }
        [IO.File]::Replace($temp,$Path,[NullString]::Value)
        "Saved $changes context change(s)"
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
    }
}

if ($MyInvocation.InvocationName -eq '.') { return }
$mutex = [Threading.Mutex]::new($false,'Local\BasaltStrataContextSync')
try {
    try { $held = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $held = $true }
    if (!$held) { return }
    $running = Get-Process -Name strata-desktop -ErrorAction SilentlyContinue
    $result = try {
        if ($running -and !$CheckOnly) { 'Already running; sync deferred until full launch' }
        else { Sync-BasaltContext $ConfigPath $CheckOnly.IsPresent }
    } catch { 'Could not sync; keeping existing configuration' }
    if ($CheckOnly -or $SyncOnly) { $result; return }
    if (!$running) {
        try { @((Get-Date -Format s)) + @($result) | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'last-sync.log') -Encoding UTF8 } catch {}
    }
    Start-Process -FilePath $StrataExe -WorkingDirectory (Split-Path $StrataExe) -WindowStyle Normal
} finally {
    if ($held) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
