# Text Auto Typing

A small Windows GUI that types pasted text into whatever window has keyboard
focus, using the Windows `SendInput` API in Unicode mode (Hebrew and other
scripts included). Useful when clipboard redirection is blocked in a remote
session: run it locally, paste the text, focus the remote field, and it types
it in. Press `Esc` to stop. No third-party packages are needed to run the
source (tkinter + ctypes only).

## Run from source
```
python type_text.pyw
```
(Or double-click `type_text.pyw` if Python is installed.)

## Standalone executable
Download `type_text.exe` from the
[latest release](https://github.com/assafhillel-hash/Text-Auto-Typing/releases/latest).
It is a one-file Windows build that runs without Python. It is not code-signed,
so Windows SmartScreen may show a warning.

To publish a new version, push a version tag. GitHub Actions builds the EXE and
creates the release:
```
git tag v1.0.1
git push origin v1.0.1
```
To build locally instead, run `build.bat` (needs Python; installs PyInstaller).
