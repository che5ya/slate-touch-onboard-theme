# Slate Touch Onboard Theme

A flat dark, touch-oriented theme for Onboard 1.4.1 on X11. Inspired by modern Linux tablet keyboards, with an independent palette and desktop-friendly five-row layout. No GNOME Shell, compositor, or additional resident service required.

## Install (Debian / antiX / IceWM)

Requirements: Onboard 1.4.1, Python 3 + PyGObject (normally installed with Onboard), and an active X11 user session. Run these commands from the unpacked repository as your normal desktop user, not root. Close Onboard and Onboard Settings first using their Quit menus.

```sh
bash install.sh
```

The default selects Slate Touch's theme and optional bundled touch layout, docks it at the bottom, and uses approximately 33% of the active display height (297 px for 1600×900 or 356 px for 1920×1080). It does not continually monitor resolution changes. Run `bash resize.sh` after changing resolution or rotating the screen.

To use the existing key layout and preserve existing docking settings:

```sh
bash install.sh --theme-only
```

To opt into Onboard's existing automatic display and physical keyboard detection (requires functioning AT-SPI; device detection depends on hardware):

```sh
bash install.sh --auto-show
```

To choose an explicit landscape and portrait dock height instead:

```sh
bash install.sh --height 300
```

After installation, open **Onboard** or use `onboard-settings` to inspect the theme/layout. If a previously running instance does not update, close it and launch again. The theme and layout appear as Slate Touch. If an application does not accept Korean input, quit Onboard and retry the app. This theme does not change Fcitx, IBus, XKB, input-event-source, or key-synth settings.

## Uninstall

Close Onboard and Onboard Settings first.

```sh
bash uninstall.sh
```

This restores prior user values (including unset/default state) for the Onboard settings managed by the installer and theme engine. It removes the four installed assets if unchanged; locally edited asset files are kept. Existing unrelated Onboard settings and files are untouched. The restore intentionally overwrites subsequent changes to the backed-up settings; use Onboard Settings instead if you want to retain those changes. Reinstall only after uninstalling.

## Notes

- The touch layout uses native X11 keycodes via the installed Onboard `key_defs.xml`; it does not ship or modify that file. Letter labels follow the X server layout, not the current IME composition state.
- The 한/영 key sends X11 Hangul (0xff31). Whether it switches language depends on the existing IME hotkey/key mapping. It is not an internal Hangul composition engine. If it does not work, use your existing shortcut, e.g. Shift+Space if configured, or install the theme-only variant.
- The custom layout uses ordinary keys, not GNOME's swipe gesture, language switcher, symbol paging or sliding animation. The numeric row and punctuation remain accessible with Shift. The stock Onboard layouts remain selectable.
- Auto-show and Type Cover recognition are deliberately opt-in, because Chromium/IME interaction and physical keyboard detection vary by session.
- Full-width dock respects the available work area (e.g. IceWM taskbar), not necessarily every physical pixel.
- Tested statically and against Debian's supplied GSettings schema; actual rendering, touch and Hangul behavior on Surface hardware are not verified.

## Format sources

- [Debian Onboard 1.4.1-10](https://sources.debian.org/src/onboard/1.4.1-10/)
- [Theme example](https://sources.debian.org/src/onboard/1.4.1-10/themes/Nightshade.theme/)
- [Color example](https://sources.debian.org/src/onboard/1.4.1-10/themes/Charcoal.colors/)
- [Layout example](https://sources.debian.org/src/onboard/1.4.1-10/layouts/Compact.onboard/)
- [Appearance parser](https://sources.debian.org/src/onboard/1.4.1-10/Onboard/Appearance.py/)
- [Layout parser](https://sources.debian.org/src/onboard/1.4.1-10/Onboard/LayoutLoaderSVG.py/)
- [GSettings schema](https://sources.debian.org/src/onboard/1.4.1-10/data/org.onboard.gschema.xml/)

Theme 1.3 controls visual style; colors 2.1 maps key IDs and interaction states to colors; layout 3.2 defines actions, with SVG rectangles giving positions and dimensions. Onboard searches the XDG user data directory (`~/.local/share/onboard` by default) before packaged assets. Files in this project are original; no GNOME artwork or Onboard source/assets redistributed. Onboard itself is GPL-3-or-later and is a separate dependency.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

MIT — see [LICENSE](../LICENSE).
