# حذف ClipNest نصب‌شده با بستهٔ deb

این راهنما فقط برای نسخه‌ای است که با فایل `.deb` نصب شده است.

## ۱. برنامه را ببند

اگر ClipNest باز است، از منوی سینی سیستم **خروج** را بزن. بستن پنجره کافی نیست.

## ۲. بسته را حذف کن

فقط برنامه را حذف می‌کند و تاریخچه را نگه می‌دارد:

```bash
sudo apt remove clipnest
```

اگر می‌خواهی فایل‌های بسته هم کامل پاک شوند:

```bash
sudo apt purge clipnest
```

اسکریپت حذف هم همین کار را انجام می‌دهد و میانبر کاربر را برمی‌دارد:

```bash
sudo packaging/linux-deb/uninstall.sh
```

برای پاک کردن تاریخچه همراه حذف:

```bash
sudo packaging/linux-deb/uninstall.sh --with-data
```

## ۳. فایل‌های کاربر را در صورت نیاز پاک کن

حذف بسته این موارد را پاک نمی‌کند:

```bash
rm -f ~/.local/share/applications/clipnest.desktop
rm -f ~/.config/autostart/clipnest.desktop
rm -f ~/.local/share/icons/hicolor/*/apps/clipnest.png
```

تاریخچهٔ کلیپ‌بورد جداست. فقط اگر می‌خواهی همهٔ کلیپ‌های ذخیره‌شده پاک شوند:

```bash
rm -rf ~/.local/share/ClipNest
```

اگر `XDG_DATA_HOME` تنظیم شده باشد، تاریخچه در `$XDG_DATA_HOME/ClipNest` است.

## ۴. بررسی

```bash
dpkg -l clipnest
```

اگر بسته حذف شده باشد، وضعیت `un` یا نبودن بسته دیده می‌شود.
