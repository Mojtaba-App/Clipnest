# حذف ClipNest نصب‌شده با AppImage

این راهنما فقط برای نسخهٔ AppImage است.

دو حالت دارد:

- اجرای مستقیم فایل `ClipNest-*.AppImage` بدون نصب
- نصب در منوی برنامه‌ها با پنجرهٔ نصب

## ۱. برنامه را ببند

اگر ClipNest باز است، از منوی سینی سیستم **خروج** را بزن. بستن پنجره کافی نیست.

## ۲. اگر فقط فایل AppImage را اجرا کرده‌ای

همان فایل را پاک کن. مثلاً:

```bash
rm -f packaging/linux-appimage/dist/ClipNest-0.1.0-aarch64.AppImage
```

اگر برنامه یک‌بار اجرا شده باشد، ممکن است میانبر و آیکون کاربر هم ساخته شده باشد:

```bash
rm -f ~/.local/share/applications/clipnest.desktop
rm -f ~/.config/autostart/clipnest.desktop
rm -f ~/.local/share/icons/hicolor/*/apps/clipnest.png
```

## ۳. اگر با پنجرهٔ نصب، AppImage را نصب کرده‌ای

این دستور فایل‌هایی را پاک می‌کند که نصب‌کننده ساخته است و تاریخچه را نگه می‌دارد:

```bash
packaging/linux-appimage/uninstall.sh
```

برای پاک کردن تاریخچه همراه حذف:

```bash
packaging/linux-appimage/uninstall.sh --with-data
```

یا دستی:

```bash
rm -f ~/.local/bin/ClipNest.AppImage
rm -f ~/.local/share/applications/clipnest.desktop
rm -f ~/.config/autostart/clipnest.desktop
rm -f ~/.local/share/icons/hicolor/256x256/apps/clipnest.png
```

## ۴. تاریخچه را فقط در صورت نیاز پاک کن

```bash
rm -rf ~/.local/share/ClipNest
```

اگر `XDG_DATA_HOME` تنظیم شده باشد، تاریخچه در `$XDG_DATA_HOME/ClipNest` است.

حذف AppImage تاریخچه را نگه می‌دارد. پوشهٔ داده را فقط وقتی پاک کن که دیگر به کلیپ‌های ذخیره‌شده نیاز نداری.
