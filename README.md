# !!AI USAGE DISCLAIMER!!!
The code of this project was fully vibe-codded with 

# L-Compressor

100% local image and video compression application.

<div align="center">
  <img src="assets/image/Banner.png" width="100%"/>
</div>

## Description

L-Compressor is a project developed in Python as part of my Bac Pro CIEL.
It offers an intuitive interface with a simple mode for quick use, and an advanced mode for more precise control over compression settings.

## Features
- File selection (images and videos)
- Drag & drop support (Windows) / paste a copied file with Ctrl+V (Linux)
- Image and video preview
- Built-in video playback
- Simple and advanced mode
- Image compression (quality, resolution, target size)
- Video compression with FFmpeg: constant quality (CRF) or average bitrate, FPS, resolution
- File information display (size, dimensions, duration, etc.)
- Live progress (percentage and estimated time remaining) shown on the Compress button
- Double-click to edit slider values

## Preview

<div align="center">
  <table>
    <tr>
      <td align="center">
        <b>File selection</b><br/>
        <img src="assets/image/select.png" width="250"/>
      </td>
      <td align="center">
        <b>Image compression</b><br/>
        <img src="assets/image/image.png" width="250"/>
      </td>
      <td align="center">
        <b>Image compression (advanced)</b><br/>
        <img src="assets/image/image-advanced.png" width="250"/>
      </td>
    </tr>
    <tr>
      <td align="center">
        <b>Video compression</b><br/>
        <img src="assets/image/video.png" width="250"/>
      </td>
      <td align="center">
        <b>Video compression (advanced)</b><br/>
        <img src="assets/image/video-advanced.png" width="250"/>
      </td>
      <td></td>
    </tr>
  </table>
</div>

## Technologies used

- Python
- CustomTkinter (GUI)
- FFmpeg (video processing)
- Pillow (image processing)
- tkinterdnd2 (drag & drop, Windows)
- VLC / python-vlc (video playback)

### Download the executable (Windows)

[![Download from GitHub Releases](https://img.shields.io/badge/Download-GitHub%20Releases-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/nath89-52/L-Compressor/releases)

## Project layout

```
src/main.py        application (GUI)
src/core.py        GUI-free helpers (config, ffmpeg lookup, CRF conversion)
assets/            logo and README images
ffmpeg/windows/    put ffmpeg.exe here (Windows builds only, not committed)
vlc/               put libvlc.dll, libvlccore.dll and plugins/ here (Windows builds only, not committed)
tests/             pytest tests
```

## Installation

```bash
git clone https://github.com/nath89-52/L-Compressor.git
cd L-Compressor
python -m venv venv
```

### Linux

```bash
# Arch
sudo pacman -S python tk ffmpeg vlc git zenity xdg-desktop-portal-gtk wl-clipboard
# Ubuntu / Debian
sudo apt install python3 python3-venv python3-tk ffmpeg vlc git zenity wl-clipboard

source venv/bin/activate
pip install -r requirements.txt
python src/main.py
```

FFmpeg and VLC come from the system packages. Settings are stored in `~/.config/L-Compressor/config.json`.

Optional packages:
- `zenity` (or `kdialog` on KDE): opens your desktop's native file picker. Without it, the app falls back to the basic Tk dialog.
- `wl-clipboard` (Wayland) or `xclip` (X11): needed for pasting a copied file with Ctrl+V.

> **Known limitation (Linux / Wayland):** drag & drop does not work reliably. The app runs through XWayland and
> some compositors (e.g. Hyprland) don't forward file drops from native Wayland apps.
> Use the select button, **Ctrl+V** (copy a file in your file manager, then paste it in the app),
> or open a file directly: `python src/main.py video.mp4`.

### Windows

```bat
venv\Scripts\activate
pip install -r requirements.txt
python src\main.py
```

FFmpeg: put `ffmpeg.exe` in `ffmpeg\windows\` (or add FFmpeg to the PATH).
Video preview: put `libvlc.dll`, `libvlccore.dll` and the `plugins\` folder in `vlc\`
(from a VLC 64-bit zip), or install VLC. Settings are stored in `%APPDATA%\L-Compressor\config.json`.

## Build an executable

```bash
pip install -r requirements-dev.txt
pyinstaller L-Compressor.spec
```

The same `.spec` works on both systems. On Windows it embeds `ffmpeg.exe` and the VLC files
(they must be present in `ffmpeg/windows/` and `vlc/` first). On Linux the binary uses the system FFmpeg and VLC.
The result is in `dist/L-Compressor`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Usage

- Run `python src/main.py` or launch the executable
- Select a file with the button, drag & drop it (Windows), or paste it with Ctrl+V (Linux)
- Choose compression settings
- Click Compress and choose where to save

## Available modes

### Simple mode
Quick quality adjustment.

### Advanced mode
**Images:** minimum quality, resolution, target size
**Videos:** resolution, FPS (only values up to the source FPS), and an encoding mode switch like HandBrake: *constant quality* (CRF slider) or *average bitrate* (kbps slider). Both sliders stay visible, the unused one is greyed out.

## Troubleshooting

Run the app with debug output:

```bash
LC_DEBUG=1 python src/main.py
```

- **Black video preview (Linux):** VLC hardware decoding is disabled by default to avoid this. If the preview still fails,
  a message appears under the video; check the terminal output with `LC_DEBUG=1`.
- **"FFmpeg introuvable" warning:** install `ffmpeg` (Linux) or put `ffmpeg.exe` in `ffmpeg/windows/` (Windows).

## Roadmap

- [x] Drag & Drop
- [x] Video preview
- [x] Linux support
- [ ] Working drag & drop on Wayland
- [ ] Compression history
- [ ] Custom themes
- [ ] Size estimation before compression

## About the project

This project was developed as part of my Bac Pro CIEL and allowed me to learn Python application
development, the use of multimedia libraries, and the creation of graphical user interfaces.

For any suggestion, advice or feedback, open an issue on GitHub.
