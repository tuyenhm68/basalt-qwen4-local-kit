param([Parameter(Mandatory=$true)][string]$Launcher)
$ErrorActionPreference = 'Stop'
$path = (Get-Item -LiteralPath $Launcher).FullName
# Map bytes one-to-one so comments, credentials, BOM and line endings survive unchanged.
$encoding = [Text.Encoding]::GetEncoding(28591)
$text = $encoding.GetString([IO.File]::ReadAllBytes($path))
$assign = [regex]'(?im)^[ \t]*@?set[ \t]+"?MAX_CONTEXT=[^\r\n]*'
$lines = $assign.Matches($text)
if (!$lines.Count) { return }
if ($lines.Count -ne 1 -or $lines[0].Value -notmatch '^[ \t]*@?set[ \t]+("MAX_CONTEXT=[0-9]+"|MAX_CONTEXT=[0-9]+)[ \t]*$') {
    throw 'Launcher tuy chinh: khong tim thay mot gia tri MAX_CONTEXT co dinh duy nhat.'
}
$pos = $lines[0].Index + $lines[0].Value.IndexOf('set', [StringComparison]::OrdinalIgnoreCase)
$updated = $text.Insert($pos, 'if not defined MAX_CONTEXT ')
$id = [guid]::NewGuid().ToString('N')
$backup = "$path.$id.bak"
$temp = "$path.$id.tmp"
try {
    [IO.File]::WriteAllBytes($temp, $encoding.GetBytes($updated))
    if ($encoding.GetString([IO.File]::ReadAllBytes($path)) -cne $text) {
        throw 'Launcher da thay doi. Hay chay lai start.bat.'
    }
    [IO.File]::Replace($temp, $path, $backup)
    Write-Host "Da nang cap launcher. Ban sao luu: $backup"
} finally {
    if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
}
