$WshShell = New-Object -ComObject WScript.Shell
$DesktopPath = [System.Environment]::GetFolderPath([System.Environment+SpecialFolder]::Desktop)
$ShortcutPath = Join-Path -Path $DesktopPath -ChildPath "ScholasticPulse V4 (Shinobi Edition).lnk"
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "D:\THARUN PROJECT\dist\ScholasticPulse_V4.exe"
$Shortcut.WorkingDirectory = "D:\THARUN PROJECT\dist"
$Shortcut.IconLocation = "D:\THARUN PROJECT\VERSION_4_WORKPLACE\scholasticpulse_v4.ico"
$Shortcut.Description = "ScholasticPulse V4 — Tharun's Modern PyWebView Study & Exam Architect"
$Shortcut.Save()
Write-Host "[PASS] Desktop shortcut refreshed with custom V4 icon at: $ShortcutPath"
