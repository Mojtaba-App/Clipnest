# بسته‌های نصب ClipNest

هر سیستم‌عامل پوشهٔ جدا دارد. بعد از تغییر برنامه، خروجی‌ها را دوباره بساز تا بسته‌ها به‌روز بمانند.

| پوشه | خروجی |
|---|---|
| [`linux-deb/`](linux-deb/README.md) | بستهٔ `.deb` اوبونتو و دبیان، با پنجرهٔ تأیید شرایط |
| [`linux-appimage/`](linux-appimage/README.md) | فایل قابل‌حمل AppImage، با نصب اختیاری در منوی برنامه‌ها |
| [`windows/`](windows/README.md) | نصاب Inno Setup با صفحه‌های خوش‌آمد، شرایط، پوشه، میانبر و شروع خودکار |

ساخت همهٔ خروجی‌هایی که این سیستم می‌تواند بسازد:

```bash
.venv/bin/python packaging/build.py all
```

ساخت جدا برای لینوکس:

```bash
packaging/linux-deb/build.sh
packaging/linux-appimage/build.sh
```

نصاب ویندوز روی خود ویندوز کامل می‌شود:

```powershell
packaging\windows\build.ps1
```

فایل‌های مشترک در `common/` هستند: تنظیم ساخت، شرایط استفاده، آیکون، و پنجرهٔ تأیید لینوکس.

فایل‌های ساخته‌شده در `dist/` هر پوشه نوشته می‌شوند. گیت این فایل‌های حجیم را نادیده می‌گیرد. بعد از clone دوباره ساخته شوند.

## نصب

پنجرهٔ تأیید لینوکس:

```bash
.venv/bin/python packaging/common/installer.py deb packaging/linux-deb/dist/clipnest_0.1.0_arm64.deb
.venv/bin/python packaging/common/installer.py appimage packaging/linux-appimage/dist/ClipNest-0.1.0-aarch64.AppImage
```

نام معماری داخل فایل به سیستم سازنده بستگی دارد. این رزبری‌پای فایل‌های `arm64` و `aarch64` می‌سازد.

پنجرهٔ تأیید شرایط استفاده را نشان می‌دهد. تا شرایط پذیرفته نشود، دکمهٔ نصب فعال نمی‌شود.

## حذف

اول ClipNest را از سینی سیستم ببند. حذف برنامه تاریخچه را نگه می‌دارد، مگر اینکه پوشهٔ داده را خودت پاک کنی.

| روش نصب | راهنما | دستور اصلی |
|---|---|---|
| بستهٔ `.deb` | [`linux-deb/UNINSTALL.md`](linux-deb/UNINSTALL.md) | `sudo apt remove clipnest` |
| AppImage | [`linux-appimage/UNINSTALL.md`](linux-appimage/UNINSTALL.md) | `packaging/linux-appimage/uninstall.sh` |
| ویندوز | [`windows/UNINSTALL.md`](windows/UNINSTALL.md) | Settings → Apps → ClipNest → Uninstall |

راهنمای انگلیسی: [README.md](README.md)
