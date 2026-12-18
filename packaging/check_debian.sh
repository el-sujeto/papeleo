#!/bin/sh
# Install and remove the real package only inside a disposable Debian CI container.
set -eu
test "$(id -u)" = 0
test ! -e /opt/paperwork-local
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends ./dist/Paperwork-Debian-amd64.deb desktop-file-utils
desktop-file-validate /usr/share/applications/paperwork-local.desktop
test "$(dpkg-query -W -f='${Version}' paperwork-local)" = "$(dpkg-deb -f dist/Paperwork-Debian-amd64.deb Version)"
test "$(dpkg-query -W -f='${Maintainer}' paperwork-local)" = "$(dpkg-deb -f dist/Paperwork-Debian-amd64.deb Maintainer)"
useradd -m tester
runuser -u tester -- paperwork-cli list
runuser -u tester -- env PAPERWORK_CORE_ONLY=1 python packaging/check.py /usr/bin/paperwork-desktop
runuser -u tester -- python packaging/check_console.py /usr/bin/paperwork-cli
apt-get install -y --no-install-recommends libreoffice-writer tesseract-ocr tesseract-ocr-eng
runuser -u tester -- python packaging/check.py /usr/bin/paperwork-desktop
apt-get purge -y paperwork-local
test ! -e /opt/paperwork-local
test ! -L /usr/bin/paperwork-cli
test ! -L /usr/bin/paperwork-desktop
test ! -e /usr/share/applications/paperwork-local.desktop
