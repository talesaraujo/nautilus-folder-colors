# Nautilus Folder Colors
#
#   make install                 per-user install into ~/.local (default)
#   sudo make install PREFIX=/usr  system-wide install
#   make uninstall [PREFIX=...]    also resets your colored folders
#   make reset-folders           reset your colored folders to the default icon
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

.PHONY: all install uninstall reset-folders icons pot update-po check clean

all: $(MO_FILES)

build/locale/%/LC_MESSAGES/$(DOMAIN).mo: po/%.po
	@mkdir -p $(dir $@)
	msgfmt --check-format -o $@ $<

install: all
	install -Dm644 extension/$(DOMAIN).py $(EXT_DIR)/$(DOMAIN).py
	install -Dm644 -t $(PKG_DIR) extension/nautilus_folder_colors/*.py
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

# Colored folders would show a generic file icon once the icons are gone, so
# reset them first. The registry and generated icons are per user: a
# system-wide uninstall run as root can't reach other users' folders.
uninstall:
	@if [ -z "$(DESTDIR)" ] && [ "$$(id -u)" != 0 ] && [ -f $(PKG_DIR)/reset.py ]; then \
		PYTHONPATH=$(EXT_DIR) $(PYTHON) -m nautilus_folder_colors.reset --purge; \
	elif [ -z "$(DESTDIR)" ]; then \
		echo "note: each user should run 'make reset-folders' before a system-wide uninstall."; \
	fi
	rm -f $(EXT_DIR)/$(DOMAIN).py
	rm -rf $(PKG_DIR)
	rm -f $(ICON_DIR)/nfc-folder-*.svg
	@echo "Uninstalled. Restart Files with: nautilus -q"

reset-folders:
	PYTHONPATH=extension $(PYTHON) -m nautilus_folder_colors.reset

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
