#!/bin/sh
# Install and remove the real package only inside a disposable Debian CI container.
set -eu
test "$(id -u)" = 0
test ! -e /opt/papeleo
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends ./dist/Papeleo-Debian-amd64.deb desktop-file-utils
desktop-file-validate /usr/share/applications/papeleo.desktop
test "$(dpkg-query -W -f='${Version}' papeleo)" = "$(dpkg-deb -f dist/Papeleo-Debian-amd64.deb Version)"
test "$(dpkg-query -W -f='${Maintainer}' papeleo)" = "$(dpkg-deb -f dist/Papeleo-Debian-amd64.deb Maintainer)"
cmp /usr/share/doc/papeleo/copyright /opt/papeleo/_internal/static/licenses.txt
useradd -m tester
runuser -u tester -- papeleo-cli list
runuser -u tester -- env PAPERWORK_CORE_ONLY=1 python packaging/check.py /usr/bin/papeleo-desktop
runuser -u tester -- python packaging/check_console.py /usr/bin/papeleo-cli
apt-get install -y --no-install-recommends libreoffice-writer tesseract-ocr tesseract-ocr-eng
runuser -u tester -- python packaging/check.py /usr/bin/papeleo-desktop
apt-get purge -y papeleo
test ! -e /opt/papeleo
test ! -L /usr/bin/papeleo-cli
test ! -L /usr/bin/papeleo-desktop
test ! -e /usr/share/applications/papeleo.desktop
