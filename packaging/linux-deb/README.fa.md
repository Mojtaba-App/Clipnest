# ClipNest برای لینوکس (.deb)

این پوشه بستهٔ نصب اوبونتو و دبیان را نگه می‌دارد.

- `dist/clipnest_<version>_<arch>.deb` بستهٔ نصب است.
- `../common/installer.py` پنجره‌ای با شرایط استفاده باز می‌کند. نصب فقط بعد از پذیرش شرایط ادامه پیدا می‌کند.

روی این دستگاه فایل فعلی `dist/clipnest_0.1.0_arm64.deb` است.

این بسته به `libxcb-cursor0` وابسته است.

## ساخت

از ریشهٔ پروژه:

```bash
packaging/linux-deb/build.sh
```

یا:

```bash
.venv/bin/python packaging/build.py deb
```

## نصب

با پنجرهٔ تأیید:

```bash
.venv/bin/python packaging/common/installer.py deb packaging/linux-deb/dist/clipnest_*.deb
```

یا با مدیر بسته:

```bash
sudo apt install ./packaging/linux-deb/dist/clipnest_*.deb
```

بعد از نصب، ClipNest را از منوی برنامه‌ها باز کن.

## حذف

مراحل دقیق در [UNINSTALL.md](UNINSTALL.md) آمده است.

```bash
sudo apt remove clipnest
```

تاریخچه در `~/.local/share/ClipNest` می‌ماند، مگر اینکه خودت آن پوشه را پاک کنی.

راهنمای انگلیسی: [README.md](README.md)
