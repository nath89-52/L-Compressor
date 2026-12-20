# !!AI USAGE DISCLAIMER!!!
The code of this project was fully vibe-codded with 

# L-Compressor

100% local image and video compression application.

<div align="center">
<<<<<<< HEAD
  <img src="image/Banner.png" width="100%"/>
=======
  <img src="assets/image/Banner.png" width="100%"/>
>>>>>>> ee10c3a (Initial Linux version)
</div>

## Description

<<<<<<< HEAD
L-Compressor is a project developed in Python as part of my first year of Bac Pro CIEL.
=======
L-Compressor is a project developed in Python as part of my Bac Pro CIEL.
>>>>>>> ee10c3a (Initial Linux version)
It offers an intuitive interface with a simple mode for quick use, and an advanced mode for more precise control over compression settings.

## Features
- File selection (images and videos)
<<<<<<< HEAD
- Drag & drop support
=======
- Drag & drop support (Windows) / paste a copied file with Ctrl+V (Linux)
>>>>>>> ee10c3a (Initial Linux version)
- Image and video preview
- Built-in video playback
- Simple and advanced mode
- Image compression (quality, resolution, target size)
<<<<<<< HEAD
- Video compression with FFmpeg (CRF, bitrate, FPS, resolution)
- File information display (size, dimensions, duration, etc.)
=======
- Video compression with FFmpeg: constant quality (CRF) or average bitrate, FPS, resolution
- File information display (size, dimensions, duration, etc.)
- Live progress (percentage and estimated time remaining) shown on the Compress button
>>>>>>> ee10c3a (Initial Linux version)
- Double-click to edit slider values

## Preview

<div align="center">
  <table>
    <tr>
      <td align="center">
        <b>File selection</b><br/>
<<<<<<< HEAD
        <img src="image/select.png" width="250"/>
      </td>
      <td align="center">
        <b>Image compression</b><br/>
        <img src="image/image.png" width="250"/>
      </td>
      <td align="center">
        <b>Image compression (advanced)</b><br/>
        <img src="image/image-advanced.png" width="250"/>
=======
        <img src="assets/image/select.png" width="250"/>
      </td>
      <td align="center">
        <b>Image compression</b><br/>
        <img src="assets/image/image.png" width="250"/>
      </td>
      <td align="center">
        <b>Image compression (advanced)</b><br/>
        <img src="assets/image/image-advanced.png" width="250"/>
>>>>>>> ee10c3a (Initial Linux version)
      </td>
    </tr>
    <tr>
      <td align="center">
        <b>Video compression</b><br/>
<<<<<<< HEAD
        <img src="image/video.png" width="250"/>
      </td>
      <td align="center">
        <b>Video compression (advanced)</b><br/>
        <img src="image/video-advanced.png" width="250"/>
=======
        <img src="assets/image/video.png" width="250"/>
      </td>
      <td align="center">
        <b>Video compression (advanced)</b><br/>
        <img src="assets/image/video-advanced.png" width="250"/>
>>>>>>> ee10c3a (Initial Linux version)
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
<<<<<<< HEAD
- tkinterdnd2 (drag & drop)
- VLC (video playback)

## Installation

### 1. Clone the project

```bash
git clone https://github.com/nath89-52/L-Compressor.git
cd L_Compressor
```

### 2. Install dependencies

```bash
pip install customtkinter pillow tkinterdnd2
```

#### Video preview (optional)

To enable video preview:

- The files `libvlc.dll`, `libvlccore.dll` and the `plugins/` folder must be in the project directory *(already included in the repo)*
- The `python-vlc` Python module:

```bash
pip install python-vlc
```

> ℹ️ Installing VLC Media Player is **not required**, the included files are sufficient.

### 3. Install FFmpeg

FFmpeg is required for this project to work.

- Download FFmpeg: https://ffmpeg.org/download.html
- Extract the archive
- Place `ffmpeg.exe` in the same folder as the script  
or add FFmpeg to the system PATH (recommended)

### 4. Run the application

```bash
python main.py
```

## Build the executable

### First build (generates the .spec file)
```bash
pyinstaller --onefile --windowed --name "L Compressor" --add-binary "ffmpeg.exe;." --add-binary "vlc/libvlc.dll;vlc" --add-binary "vlc/libvlccore.dll;vlc" --add-data "vlc/plugins;vlc/plugins" --icon=logo.ico main.py
```

### Subsequent builds using the .spec file
```bash
pyinstaller "L Compressor.spec"
```

> ⚠️ Do not re-run the first command after modifying the `.spec` file, it will overwrite it.

### Download the executable

[![Download from GitHub Releases](https://img.shields.io/badge/Download-GitHub%20Releases-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/nath89-52/L-Compressor/releases/tag/v1.0.0)

## Usage
- Run via terminal (`python main.py`) or launch the `.exe`
- Select a file or drag it into the window
- Choose compression settings
- Click Compress
- Choose the save location

## Available modes
### Simple mode
Quick quality adjustment

### Advanced mode
#### Images:
- Minimum quality
- Resolution
- Target size

#### Videos:
- Resolution
- FPS
- Custom bitrate
=======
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
>>>>>>> ee10c3a (Initial Linux version)

## Roadmap

- [x] Drag & Drop
- [x] Video preview
<<<<<<< HEAD
=======
- [x] Linux support
- [ ] Working drag & drop on Wayland
>>>>>>> ee10c3a (Initial Linux version)
- [ ] Compression history
- [ ] Custom themes
- [ ] Size estimation before compression

## About the project

<<<<<<< HEAD
This is my first project published on GitHub.

It was developed as part of my first year of Bac Pro CIEL and allowed me to learn Python application development, the use of multimedia libraries, and the creation of graphical user interfaces.

Feedback, advice and suggestions are welcome.

## Contact

For any suggestion, advice or feedback:

You can:
- open an issue on GitHub
- propose improvements
- report bugs

## License

MIT License

Copyright (c) 2026 nath89-52

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
=======
This project was developed as part of my Bac Pro CIEL and allowed me to learn Python application
development, the use of multimedia libraries, and the creation of graphical user interfaces.

For any suggestion, advice or feedback, open an issue on GitHub.
>>>>>>> ee10c3a (Initial Linux version)
