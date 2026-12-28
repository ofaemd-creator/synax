<#
  Synax SMZ App — Windows Launcher & Desktop Shortcut Creator
#>
param(
  [switch]$CreateDesktopShortcut
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AppPy = if (Test-Path (Join-Path $ScriptDir "smz_folder_app.py")) {
  Join-Path $ScriptDir "smz_folder_app.py"
} else {
  Resolve-Path (Join-Path $ScriptDir "..\..\src\synax\smz_folder_app.py")
}

if ($CreateDesktopShortcut) {
  $WshShell = New-Object -ComObject WScript.Shell
  $Desktop = [Environment]::GetFolderPath("Desktop")
  $Shortcut = $WshShell.CreateShortcut((Join-Path $Desktop "Synax SMZ App.lnk"))
  $Shortcut.TargetPath = (Join-Path $ScriptDir "Synax SMZ App.bat")
  $Shortcut.WorkingDirectory = $ScriptDir
  $Ico = Join-Path $ScriptDir "AppIcon.ico"
  if (Test-Path $Ico) { $Shortcut.IconLocation = $Ico }
  $Shortcut.Description = "Synax SMZ App — SynaxCode Akilli Sikistirma Programi"
  $Shortcut.Save()
  Write-Host "Masaustu kisayolu olusturuldu: Synax SMZ App.lnk"
  exit 0
}

$Py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
$ArgsList = if ($Py -eq "py") { @("-3", "`"$AppPy`"") } else { @("`"$AppPy`"") }
Start-Process -FilePath $Py -ArgumentList $ArgsList -WindowStyle Hidden
