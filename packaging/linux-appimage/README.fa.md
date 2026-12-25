# ClipNest برای لینوکس (AppImage)

این پوشه نسخهٔ قابل‌حمل لینوکس را نگه می‌دارد.

- `dist/ClipNest-<version>-<arch>.AppImage` فایل اجراست.
- نصب اختیاری با پنجرهٔ شرایط انجام می‌شود و برنامه را در منوی کاربر قرار می‌دهد.

روی این دستگاه فایل فعلی `dist/ClipNest-0.1.0-aarch64.AppImage` است.

## ساخت

از ریشهٔ پروژه:

```bash
packaging/linux-appimage/build.sh
```

یا:

```bash
.venv/bin/python packaging/build.py appimage
```

## اجرای مستقیم

```bash
chmod +x packaging/linux-appimage/dist/ClipNest-*.AppImage
packaging/linux-appimage/dist/ClipNest-*.AppImage
```

اگر سیستم FUSE نداشته باشد:

```bash
packaging/linux-appimage/dist/ClipNest-*.AppImage --appimage-extract-and-run
```

## نصب در منوی برنامه‌ها

```bash
.venv/bin/python packaging/common/installer.py appimage packaging/linux-appimage/dist/ClipNest-*.AppImage
```

بعد از پذیرش شرایط، نصب‌کننده فایل را در `~/.local/bin/ClipNest.AppImage` می‌گذارد و میانبر کاربر را می‌سازد.

## حذف

مراحل دقیق در [UNINSTALL.md](UNINSTALL.md) آمده است.

```bash
packaging/linux-appimage/uninstall.sh
```

تاریخچه در `~/.local/share/ClipNest` می‌ماند، مگر اینکه خودت آن پوشه را پاک کنی.

راهنمای انگلیسی: [README.md](README.md)
