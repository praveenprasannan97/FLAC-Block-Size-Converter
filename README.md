# FLAC Block Size Converter

A simple python script to re-encode FLAC files with a block size of 2048 / 4096 / 4608 / 8192 while preserving metadata and album artwork for improved compatibility with the *FiiO SNOWSKY ECHO / ECHO Mini* and other high-resolution digital audio players.


<img src="docs/fiio_echo.jpg" alt="Screenshot" height="400">


### Features
  
- Batch processes every ".flac" file in the current folder and sub folders.
- Converts FLAC block size to prefered block size and compression.
- Preserves all FLAC tags (artist, album, track number, etc.).
- Preserves embedded cover art.
- Resizes cover art to a maximum of 640×640 (only if larger).
- Outputs converted files to a separate "Converted" folder.
  
### Requirements

- [Python](https://www.python.org/)  
- [FLAC](https://github.com/xiph/flac)
- [ImageMagick](https://github.com/imagemagick/imagemagick)
  
---
  
# How To Use FLAC Block Size Converter
  
## For Windows

### Install Python3

Download Python from https://www.python.org/ OR Install Python 3.14 using Winget:

Open PowerShell or Command Prompt as Administrator and run:

```powershell
winget install Python.Python.3.14
```
  
### Install FLAC
  
Install FLAC using Winget:
  
```powershell
winget install Xiph.FLAC
```
  
### Install ImageMagick
  
Install ImageMagick using Winget:
  
```powershell
winget install ImageMagick.ImageMagick
```
  
### Download the project
  
Clone the repository or download it as a ZIP and extract it.
  
```powershell
git clone https://github.com/praveenprasannan97/FLAC-Block-Size-Converter.git
```
  
### Copy flac_block_size_converter_windows.py file with FLAC files
  
Place the "flac_block_size_converter_windows.py" script in the folder containing the FLAC files you want to convert. You can organise flac files into subfolders, it will be replicted in Converted folder.
  
Example:
```text
Audio Files
│
├── Audio1.flac
├── Audio2.flac
├── Audio3.flac
├── Sub Folder
|   ├── Audio4.flac
|   └── Audio5.flac
└── flac_block_size_converter_windows.py
```
  
### Run the converter
  
***Simply double-click:***
  
flac_block_size_converter_windows.py
  
or ***open Command Prompt in the folder and run:***
  
```cmd
python flac_block_size_converter_windows.py
```

***Then select block size and compression by entering 1 to 4 in the terminal***
if you enter without a number default values (4608 block size and highest compression 8) will be applied.
  
The script will automatically process every ".flac" file in the current folder and the sub folders. if the file already exist in Converted folder, it will be skipped without converting again
  
### Output
  
Converted files are written to:
  
Converted
  
The original FLAC files are never modified.
  

## For Linux
  
### Install FLAC & ImageMagick
  
### Ubuntu/Debian
  
```bash
sudo apt update
sudo apt install python3 flac imagemagick
```
### Fedora
  
```bash
sudo dnf install python3 flac ImageMagick
```
  
### Arch Linux
  
```bash
sudo pacman -S python flac imagemagick
```
  
### Download the project
  
Clone the repository or download it as a ZIP and extract it.
  
```bash
git clone https://github.com/praveenprasannan97/FLAC-Block-Size-Converter.git
```
  
### Copy .py file with FLAC files
  
Place the "flac_block_size_converter_linux.py" script in the folder containing the FLAC files you want to convert.
  
Example:
```text
Audio Files
│
├── Audio1.flac
├── Audio2.flac
├── Audio3.flac
├── Sub Folder
|   ├── Audio4.flac
|   └── Audio5.flac
└── flac_block_size_converter_linux.py
```

  
### Run the converter
  
***open Terminal in the folder and run:***
  
```bash
python3 flac_block_size_converter_linux.py
```
  
The script will automatically process every ".flac" file in the current folder and the sub folders. if the file already exist in Converted folder, it will be skipped without converting again
  
### Output
  
Converted files are written to:
  
Converted
  
The original FLAC files are never modified.

---

# How The Script works

1. Scans the selected folder and its subfolders for FLAC files.
2. Asks the user to select the desired FLAC block size and compression level.
3. Reads all metadata from the original FLAC file
4. Extracts embedded cover artwork, if available
5. Displays the original block size
6. Decodes and re-encodes FLAC directly using the user-selected block size and compression level (Linux only)
7. Decodes the FLAC to WAV before re-encoding (Windows only).
8. Re-encodes using the user-selected block size and compression level (Windows only).
9. Restores all original metadata (excluding TIDAL_DATA).
10. Resizes embedded artwork to a maximum of 640×640 pixels.
11. Embeds the resized artwork into the converted FLAC file.
12. Saves the finished file in the Converted folder with the original folder structure inside the Converted folder.
13. Displays a conversion summary, including successful, skipped, and failed files.

---

### Example Console Output
  
```text
╔══════════════════════════════════════════════╗
║                                              ║
║           FLAC BLOCK SIZE CONVERTER          ║
║                                              ║
╠══════════════════════════════════════════════╣
║                                              ║
║       Converts FLAC audio block sizes        ║
║         Preserves existing metadata          ║
║    Resizes cover art to a maximum 640x640    ║
║                                              ║
╚══════════════════════════════════════════════╝

Select FLAC block size, (Default 4608, Best for Audio players)
1) 2048
2) 4096
3) 4608
4) 8192
Enter choice [1-4]: 2

Select FLAC compression level, (Default 8, For lowest possible size)
1) 0
2) 2
3) 5
4) 8
Enter choice [1-4]: 3

Block size set to: 4096
Compression level set to: 5

Scanning: D:\Audio Files
Found 2 .flac file(s):

=== Audio1.flac ===
Original Block Size     : 4608
Output Block Size       : 4096
Output Compression Level: 5
Tags found              : 12
Original Cover          : 2560x2560
Output Cover            : 640x640
Saved: Converted\Audio1.flac

=== Audio2.flac ===
Skipped: file already exists in Converted

Temp folder deleted.

===== Summary =====
Total FLAC files found : 2
Converted              : 1
Skipped (already exist): 1
Failed                 : 0

Press any key to exit...
```
  
---
  
## License
  
This project is released under the AGPL-3.0 License. Feel free to modify and distribute it.