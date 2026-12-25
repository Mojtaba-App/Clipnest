# حذف ClipNest در ویندوز

این راهنما فقط برای نسخه‌ای است که با `ClipNest-Setup.exe` نصب شده است.

## ۱. برنامه را ببند

اگر ClipNest باز است، از آیکون سینی سیستم **خروج** را بزن. بستن پنجره کافی نیست.

## ۲. برنامه را از ویندوز حذف کن

روش استاندارد:

1. `Settings` را باز کن.
2. به `Apps` و سپس `Installed apps` برو.
3. `ClipNest` را پیدا کن.
4. `Uninstall` را بزن و تأیید کن.

روش مستقیم، اگر نصب با دسترسی کاربر انجام شده باشد:

```powershell
& "$env:LOCALAPPDATA\Programs\ClipNest\unins000.exe"
```

اگر نصب برای همهٔ کاربران انجام شده باشد:

```powershell
& "$env:ProgramFiles\ClipNest\unins000.exe"
```

حذف‌کننده میانبرها و در صورت وجود، شروع خودکار ثبت‌شده توسط نصاب را هم برمی‌دارد.

## ۳. فایل‌های باقی‌مانده را در صورت نیاز پاک کن

حذف برنامه تاریخچه را پاک نمی‌کند. پوشهٔ داده:

```powershell
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\ClipNest"
```

اگر شروع خودکار از داخل خود برنامه روشن شده باشد و بعد از حذف باقی مانده باشد:

```powershell
Remove-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "ClipNest" -ErrorAction SilentlyContinue
```

## ۴. بررسی

در `Installed apps` دیگر نباید `ClipNest` دیده شود. پوشهٔ `%LOCALAPPDATA%\ClipNest` فقط وقتی باقی می‌ماند که تاریخچه را نگه داشته باشی.
