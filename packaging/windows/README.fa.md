# ClipNest برای ویندوز

این پوشه منبع نصاب ویندوز را نگه می‌دارد.

- `clipnest.iss` اسکریپت Inno Setup است: خوش‌آمد، شرایط استفاده، انتخاب پوشه، میانبر، شروع خودکار اختیاری، و اجرای برنامه در پایان.
- `dist/ClipNest-Setup.exe` بعد از ساخت موفق روی ویندوز ساخته می‌شود.
- روی لینوکس، `packaging/build.py all` منبع نصاب را به‌روز می‌کند و در `dist/README.txt` یادداشت می‌گذارد. خود فایل `.exe` روی ویندوز ساخته می‌شود.

نصب پیش‌فرض برای همان کاربر است. با دسترسی معمولی کاربر، فایل‌ها در `%LOCALAPPDATA%\Programs\ClipNest` قرار می‌گیرند.

## ساخت روی ویندوز

1. پایتون ۳.۱۰ یا جدیدتر را نصب کن.
2. [Inno Setup 6](https://jrsoftware.org/isinfo.php) را نصب کن.
3. از ریشهٔ پروژه:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
python -m pip install pyinstaller
packaging\windows\build.ps1
```

اگر Inno Setup نصب باشد، اسکریپت فایل `packaging\windows\dist\ClipNest-Setup.exe` را می‌سازد. اگر `iscc` نباشد، ساخت برنامه انجام می‌شود و اسکریپت دستور بعدی `iscc` را نشان می‌دهد.

## نصب

فایل `ClipNest-Setup.exe` را اجرا کن. متن خوش‌آمد و شرایط استفاده را بخوان، بعد پوشه، میانبر دسکتاپ اختیاری، و شروع خودکار اختیاری را انتخاب کن.

## حذف

مراحل دقیق در [UNINSTALL.md](UNINSTALL.md) آمده است.

مسیر معمول برای نصب کاربری:

```powershell
& "$env:LOCALAPPDATA\Programs\ClipNest\unins000.exe"
```

یا از Settings → Apps → ClipNest → Uninstall استفاده کن.

تاریخچه در `%LOCALAPPDATA%\ClipNest` می‌ماند، مگر اینکه خودت آن پوشه را پاک کنی.

راهنمای انگلیسی: [README.md](README.md)
