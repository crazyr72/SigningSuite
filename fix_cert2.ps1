$content = Get-Content 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Raw
$content = $content -replace "`r`n", "`n"
$lines = $content -split "`n"
# Remove duplicate line 117 (index 116) which is "  return ("
$newLines = $lines | Where-Object { $_ -ne "  return (" } | Select-Object -First 1
# Better approach: remove the second occurrence of "  return ("
$found = $false
$newLines = @()
foreach ($line in $lines) {
    if ($line -eq "  return (" -and -not $found) {
        $newLines += $line
        $found = $true
    } elseif ($line -eq "  return (" -and $found) {
        # skip this duplicate
    } else {
        $newLines += $line
    }
}
$newContent = $newLines -join "`n"
Set-Content -Path 'c:\Git\SigningSuite\frontend\src\pages\CertificatePage.jsx' -Value $newContent -Encoding utf8
Write-Host "DONE"