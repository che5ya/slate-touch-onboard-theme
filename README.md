# slate-touch-onboard-theme

Slate Touch is a modern dark theme for [Onboard](https://launchpad.net/onboard), designed for touchscreens and lightweight X11 desktops. It includes an optional compact QWERTY layout and requires no GNOME Shell components.

![Slate Touch keyboard design preview](docs/preview.svg)

*Layout and palette preview, not an application screenshot.*

## Installation

Onboard 1.4.1, Python 3 and PyGObject are required. On Debian-based distributions:

```sh
sudo apt install onboard python3-gi x11-xserver-utils
git clone https://github.com/che5ya/slate-touch-onboard-theme.git
cd slate-touch-onboard-theme
```

Close Onboard and its settings window before running the installer as your regular user.

### Theme only

```sh
bash install.sh --theme-only
```

Keeps the existing keyboard layout and window settings.

### Touch layout and theme

```sh
bash install.sh
```

Selects the bundled layout and docks the keyboard at the bottom, scaling its height to the display. To recalculate the height after changing resolution, run `bash resize.sh`.

Launch Onboard after installation. To enable automatic display and physical keyboard detection, add `--auto-show` to either installation command. Support depends on AT-SPI and the input hardware.

### Manual installation

Copy the theme files into your Onboard user themes directory:

```sh
mkdir -p "${XDG_DATA_HOME:-$HOME/.local/share}/onboard/themes"
cp themes/SlateTouch.theme themes/SlateTouch.colors "${XDG_DATA_HOME:-$HOME/.local/share}/onboard/themes/"
```

Open Onboard Settings and choose **Slate Touch** in the Themes tab. This manual method does not create a settings backup.

## Uninstallation

Close Onboard and its settings window, then run:

```sh
bash uninstall.sh
```

The script restores backed-up Onboard settings and removes unmodified installed assets. For manual installations, switch to another theme and remove the two copied files manually.

## Compatibility

Designed for Onboard 1.4.1 on X11. Validated against the Debian Trixie 1.4.1-10 configuration schema. Live rendering, auto-show and touchscreen behavior still require device testing. No system input method settings are changed. The optional Korean toggle sends the standard X11 Hangul keysym; its effect depends on the configured input method.

See [technical notes](docs/technical.md) for details and testing instructions.

## License

[MIT](LICENSE). Onboard is a separate dependency.
