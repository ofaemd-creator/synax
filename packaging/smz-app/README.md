# Synax SMZ App — Cross-Platform Packages (macOS, Windows, Linux)

**Synax SMZ App**, **SynaxCode** ile yazılmış, kurulum gerektirmeyen akıllı sıkıştırma ve klasör kasası programıdır.

## macOS (`Synax SMZ App.app`)
```bash
python3 packaging/smz-app/build_macos_app.py ~/Desktop
open ~/Desktop/"Synax SMZ App.app"
```

## Windows (`Synax SMZ App.bat` / `Synax_SMZ_App.ps1`)
- Doğrudan **`Synax SMZ App.bat`** dosyasına çift tıklayın veya PowerShell ile masaüstü kısayolu oluşturun:
```powershell
.\packaging\smz-app\Synax_SMZ_App.ps1 -CreateDesktopShortcut
```

## Linux / Diğer Platformlar (`synax-smz-app.sh`)
```bash
chmod +x packaging/smz-app/synax-smz-app.sh
./packaging/smz-app/synax-smz-app.sh
```
