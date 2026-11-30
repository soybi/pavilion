PREFIX ?= /usr/local
PYTHON ?= python3

.PHONY: install uninstall

install:
	$(PYTHON) -m pip install --no-deps --no-build-isolation --ignore-installed --root="$(DESTDIR)/" --prefix="$(PREFIX)" .
	install -Dm644 data/io.github.soybi.pavilion.desktop "$(DESTDIR)$(PREFIX)/share/applications/io.github.soybi.pavilion.desktop"
	install -Dm644 data/io.github.soybi.pavilion.svg "$(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/io.github.soybi.pavilion.svg"

uninstall:
	rm -f "$(DESTDIR)$(PREFIX)/bin/pavilion"
	rm -f "$(DESTDIR)$(PREFIX)/share/applications/io.github.soybi.pavilion.desktop"
	rm -f "$(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/io.github.soybi.pavilion.svg"
