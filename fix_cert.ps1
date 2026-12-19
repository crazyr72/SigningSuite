$content = Get-Content 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Raw
$content = $content -replace "`r`n", "`n"
$lines = $content -split "`n"
# Keep lines 1-117 (through the clean handleDelete), then lines 345+ (the return statement)
$newLines = $lines[0..116] + $lines[344..($lines.Length - 1)]
$newContent = $newLines -join "`n"
Set-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value $newContent -Encoding utf8
Write-Host "DONE"