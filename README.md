# Duplicate Media Finder

**Duplicate Media Finder** is a Windows desktop app for finding duplicate and visually similar images and videos, reviewing the candidates, and moving selected files to the Recycle Bin.

**중복 미디어 탐색기**는 이미지와 영상의 완전 중복 및 유사 후보를 찾아 검토하고, 선택한 파일을 Windows 휴지통으로 보내는 데스크톱 앱입니다.

The app automatically uses Korean when the Windows user-interface language is Korean, and English for other Windows UI languages. Language is detected each time the app starts. Windows UI 언어가 한국어면 한국어로, 그 외에는 영어로 표시되며 앱을 시작할 때마다 설정을 감지합니다.

## Download and use

1. Download `DuplicateMediaFinder.exe` from the repository's **Releases** page and run it. Python is not required.
2. Add up to five folders and choose whether to include subfolders.
3. Select **중복 탐색** (Find Duplicates), expand a group, and review its files. Double-click a file to open it in the default media player.
4. Select files to remove and choose **선택 항목 휴지통으로** (Move Selected to Recycle Bin).

## Features

- Compare up to five folders in one scan
- Find byte-for-byte duplicates using SHA-256
- Read image dimensions, format, and EXIF date when available
- Read video duration, resolution, and codec
- Find visually similar images using perceptual hashes
- Compare five representative frames from each video
- Recommend one file to keep in each group; review candidates before moving them
- Update the visible results after removing a file without rescanning the folders
- Automatically switch between Korean and English based on the Windows UI language

Pillow is bundled in the executable. Video duration and representative-frame comparison require `ffprobe` and `ffmpeg` to be installed and available on `PATH`. Exact duplicate checks work without FFmpeg. Similarity results are candidates for review and may miss edited or heavily cropped media.

## Build from source

On Windows with Python 3.12:

```powershell
python -m pip install -r requirements-build.txt
build_windows.bat
```

The build creates `DuplicateMediaFinder.exe` in the project folder. Python is not needed to run the built executable.

Windows EXE SHA-256:

```text
C8FBF8A15BA727586216482534F90F1FE73D5990E1EBC30F78ADBBB95C9EEF96
```

The executable is not code-signed. If Windows SmartScreen shows a warning, check the file's source and hash before deciding whether to run it.

## 한국어 안내

### 기능

- 최대 5개 폴더를 한 번에 비교하고 하위 폴더 검색 여부를 선택할 수 있습니다.
- SHA-256 해시로 파일 내용이 같은 완전 중복을 찾습니다.
- Pillow로 이미지 메타데이터와 유사 이미지를 분석합니다. Pillow는 EXE에 포함되어 있습니다.
- 영상 길이와 대표 장면 비교에는 FFmpeg와 FFprobe가 필요하며 PATH에 등록되어 있어야 합니다.
- 파일을 더블클릭하면 기본 플레이어로 열어 확인할 수 있습니다.
- 선택한 파일은 확인 후 휴지통으로 이동합니다. 삭제 후 나머지 결과를 다시 탐색하지 않습니다.
- Windows 사용자 인터페이스 언어에 따라 앱을 한국어 또는 영어로 표시합니다. 앱을 다시 시작하면 언어 설정을 다시 감지합니다.

### 실행

저장소의 **Releases**에서 `DuplicateMediaFinder.exe`를 내려받아 실행하세요. EXE 실행에는 Python 설치가 필요하지 않습니다. 소스에서 빌드하려면 위 명령을 사용하세요.
