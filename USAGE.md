# Duplicate Media Finder — Usage Guide

## Requirements

- Windows 10 or later
- For the packaged EXE: no Python installation is required
- `ffmpeg` and `ffprobe` on `PATH` for video duration and scene comparison
- Korean or English UI selected automatically from the Windows user-interface language

Pillow is bundled in the EXE. When running from source, install it with `python -m pip install Pillow` to enable perceptual image comparison and image metadata.

The interface uses Korean when Windows is set to Korean and English otherwise. It checks the Windows UI language when the app starts.

## Run from source

Double-click `duplicate_media_finder.pyw` or run:

```powershell
pythonw duplicate_media_finder.pyw
```

## Scan and review

1. Add up to five folders. Subfolder search is enabled by default.
2. Keep **Similar Image Comparison** and **Video Keyframe Comparison** enabled for perceptual matching.
3. Click **중복 탐색** (Find Duplicates) and expand a result group.
4. Double-click a file to open it in the default media player.
5. Use **후보 자동 선택** (Select Candidates) to select files other than the first recommended file in each group. Review them before using **선택 항목 휴지통으로** (Move Selected to Recycle Bin).

After moving a file to the Recycle Bin, the app removes that file from the current results and keeps the remaining scan results. It does not rescan all folders.

## How matches work

- **Exact match:** the SHA-256 hashes are identical.
- **Similar image:** a perceptual hash compares image appearance across different sizes and compression.
- **Similar video:** FFmpeg extracts frames around 8%, 25%, 50%, 75%, and 92% of the duration. Frame hashes are compared when durations are close.

Similarity matches are suggestions. Cropping, edits, color changes, or very different edits can cause missed or extra candidates. Open files and review them before removing anything.

---

# 사용 안내

## 필요한 환경

- Windows 10 이상
- 배포 EXE 실행에는 Python이 필요하지 않습니다.
- 영상 길이와 장면 비교에는 PATH에 등록된 `ffmpeg`, `ffprobe`가 필요합니다.
- Windows 사용자 인터페이스 언어가 한국어면 앱이 한국어로, 그 외에는 영어로 실행됩니다. 시작할 때 언어를 감지합니다.

Pillow는 EXE에 포함되어 있습니다. 소스 코드를 직접 실행한다면 `python -m pip install Pillow`로 설치하면 이미지 메타데이터와 유사 이미지 비교를 사용할 수 있습니다.

## 소스에서 실행

`duplicate_media_finder.pyw`를 더블클릭하거나 아래 명령을 실행하세요.

```powershell
pythonw duplicate_media_finder.pyw
```

## 탐색 및 검토

1. 폴더를 최대 5개 추가합니다. 하위 폴더 검색은 기본으로 켜져 있습니다.
2. 지각 비교를 하려면 **유사 이미지 비교**, **영상 주요 장면 비교**를 켭니다.
3. **중복 탐색**을 누르고 그룹을 펼쳐 결과를 확인합니다.
4. 파일을 더블클릭하면 Windows 기본 미디어 플레이어로 열립니다.
5. **후보 자동 선택**은 그룹마다 첫 번째 보관 추천 파일을 제외한 나머지를 선택합니다. 휴지통으로 보내기 전에 직접 검토하세요.

파일을 휴지통으로 옮기면 그 항목과 필요해진 그룹만 현재 결과에서 갱신합니다. 전체 폴더를 다시 탐색하지 않습니다.
