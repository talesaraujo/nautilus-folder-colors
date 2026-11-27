# Nautilus Folder Colors
#
#   make install                 per-user install into ~/.local (default)
#   sudo make install PREFIX=/usr  system-wide install
#   make uninstall [PREFIX=...]
#   make icons                   regenerate the preset icons
#   make update-po               refresh the template and translations
#   make check                   byte-compile the sources

PREFIX    ?= $(HOME)/.local
DESTDIR   ?=
DOMAIN    := nautilus-folder-colors
PYTHON    ?= python3

EXT_DIR   := $(DESTDIR)$(PREFIX)/share/nautilus-python/extensions
PKG_DIR   := $(EXT_DIR)/nautilus_folder_colors
ICON_ROOT := $(DESTDIR)$(PREFIX)/share/icons/hicolor
ICON_DIR  := $(ICON_ROOT)/scalable/places

PO_FILES  := $(wildcard po/*.po)
MO_FILES  := $(patsubst po/%.po,build/locale/%/LC_MESSAGES/$(DOMAIN).mo,$(PO_FILES))

.PHONY: all install uninstall icons pot update-po check clean

all: $(MO_FILES)

build/locale/%/LC_MESSAGES/$(DOMAIN).mo: po/%.po
	@mkdir -p $(dir $@)
	msgfmt --check-format -o $@ $<

install: all
	install -Dm644 extension/$(DOMAIN).py $(EXT_DIR)/$(DOMAIN).py
	install -Dm644 -t $(PKG_DIR) extension/nautilus_folder_colors/__init__.py \
		extension/nautilus_folder_colors/recolor.py
	install -Dm644 -t $(PKG_DIR)/templates extension/nautilus_folder_colors/templates/*
	@for mo in $(MO_FILES); do \
		lang=$$(echo $$mo | cut -d/ -f3); \
		install -Dm644 $$mo $(PKG_DIR)/locale/$$lang/LC_MESSAGES/$(DOMAIN).mo; \
	done
	install -Dm644 -t $(ICON_DIR) icons/hicolor/scalable/places/*.svg
	@if [ -z "$(DESTDIR)" ] && [ -f $(ICON_ROOT)/index.theme ]; then \
		gtk-update-icon-cache -qtf $(ICON_ROOT) || true; \
	fi
	@for old in $(HOME)/.local/share/nautilus-python/extensions/folder-color.py \
	            /usr/share/nautilus-python/extensions/folder-color.py; do \
		[ -f $$old ] && echo "warning: Folder Color is also installed ($$old); both menus will show."; \
	done; true
	@echo "Installed. Restart Files with: nautilus -q"

uninstall:
	rm -f $(EXT_DIR)/$(DOMAIN).py
	rm -rf $(PKG_DIR)
	rm -f $(ICON_DIR)/nfc-folder-*.svg
	@echo "Uninstalled. Folders colored with it keep their metadata and show a"
	@echo "generic icon until reset: gio set -t unset <folder> metadata::custom-icon-name"

icons:
	$(PYTHON) tools/generate-icons.py

pot:
	xgettext --language=Python --from-code=UTF-8 --keyword=_ --add-comments=TRANSLATORS \
		--package-name=$(DOMAIN) --files-from=po/POTFILES.in -o po/$(DOMAIN).pot

update-po: pot
	@for po in $(PO_FILES); do \
		msgmerge --quiet --update --backup=none --no-fuzzy-matching $$po po/$(DOMAIN).pot; \
		msgattrib --no-obsolete -o $$po $$po; \
	done

check:
	$(PYTHON) -m py_compile extension/$(DOMAIN).py extension/nautilus_folder_colors/*.py tools/*.py

clean:
	rm -rf build
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
