# ai-shortform-video

대본 한 편을 입력하면 **Gemini**가 씬을 기획하고, **Edge TTS**(막히면 Gemini 음성·Google 번역 음성)로 나레이션을, **Gemini 이미지 모델**로 씬 이미지를 만든 뒤
**FFmpeg**로 자막·켄 번스 효과가 들어간 9:16 쇼츠 영상을 합성하는 FastAPI 서버입니다.

## 파이프라인

```
대본 ─▶ Gemini 씬 기획 (JSON 스키마 강제, 씬 정규화, 과부하 시 예비 모델로 전환)
        └▶ 씬별 병렬 처리 (동시 실행 수 제한)
             ├ 나레이션: Edge TTS → Gemini 음성 → Google 번역 음성(gTTS) 순서로 시도
             ├ 이미지: Gemini AI → 무료 사진(Pexels·Pixabay·Openverse) → 그라디언트 배경 순서로 시도
             ├ Pillow 자막 PNG          (한글 폰트, 자동 줄바꿈, 외곽선, 반투명 박스)
             └ FFmpeg 씬 렌더링          (켄 번스 줌 인/아웃 교차, 음성 길이에 맞춤)
        └▶ FFmpeg 무손실 이어 붙이기
        └▶ 배경음악(Openverse, 씬 생성과 동시에 검색) + 전환 효과음 합성 (+faststart)
```

## 실행

### Docker (권장)

```bash
cp .env.example .env   # GEMINI_API_KEY 입력
docker build -t ai-shorts .
docker run --env-file .env -p 8000:8000 -v "$PWD/output:/app/output" ai-shorts
```

### 로컬

필요: Python 3.11+, `ffmpeg`/`ffprobe`, 한글 폰트(예: `fonts-noto-cjk`, 나눔고딕). 폰트는 자동 탐색하며 `FONT_PATH`로 지정할 수도 있습니다.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # GEMINI_API_KEY 입력
python main.py         # 개발 중 자동 재시작: python main.py --reload
```

### Windows 실행 파일 (설치 없이, 가장 쉬움)

Python·FFmpeg 설치 없이 실행 파일로 쓸 수 있습니다.

1. [Releases의 Windows 실행 파일](https://github.com/jeongguskbag-prog/ai-shortform-video/releases/tag/windows-latest)에서
   `ai-shortform-video-windows.zip`을 받아 압축을 풉니다.
2. `ai-shortform-video.exe`를 더블클릭합니다. "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누르세요
   (디지털 서명이 없는 프로그램이라 나오는 경고입니다).
3. 처음에는 메모장으로 `.env`가 열립니다. Gemini 키를 넣고 저장한 뒤 다시 실행하면 브라우저가 자동으로 열립니다.

실행 파일은 `main`에 병합될 때마다 GitHub Actions(`.github/workflows/windows-exe.yml`)가 Windows에서 테스트를 돌리고,
exe를 만들어 실제로 켜 본 뒤 올립니다. 자세한 사용법은 zip 안의 `사용법.txt`에 있습니다.

### Windows (직접 설치)

**배치 파일로 한 번에:** [`windows/install-and-run.bat`](windows/install-and-run.bat)을 받아 더블클릭하면
Python·Git·FFmpeg 설치(winget), `D:\ai-shortform-video`(D 드라이브가 없으면 `문서` 폴더)로 코드 받기, 패키지 설치,
키 입력 안내, 실행까지 자동으로 합니다. 다시 실행하면 최신 버전으로 업데이트한 뒤 실행합니다.
설치 위치는 환경변수 `AI_SHORTS_DIR`로 바꿀 수 있습니다.

**직접 명령어로:**


PowerShell에서 실행합니다. 한글 자막 폰트는 기본 설치된 맑은 고딕을 자동으로 사용합니다.

```powershell
winget install Python.Python.3.12 Gyan.FFmpeg Git.Git   # 설치 후 PowerShell을 새로 여세요
git clone https://github.com/jeongguskbag-prog/ai-shortform-video.git
cd ai-shortform-video
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1      # 막히면: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
copy .env.example .env           # 메모장으로 열어 GEMINI_API_KEY 입력: notepad .env
python main.py
```

### 안드로이드 휴대폰 (Termux)

휴대폰 안에서 서버를 돌리고 휴대폰 브라우저로 씁니다. 아이폰은 지원하지 않습니다.
아직 실제 휴대폰에서 검증하지 않은 방법이며, 처음 설치할 때 패키지 빌드로 10~30분 걸릴 수 있습니다.

1. **Termux**를 [F-Droid](https://f-droid.org/packages/com.termux/) 또는
   [GitHub 릴리스](https://github.com/termux/termux-app/releases)에서 설치합니다.
2. Termux에서:
   ```bash
   pkg install -y git
   git clone https://github.com/jeongguskbag-prog/ai-shortform-video.git
   cd ai-shortform-video
   bash scripts/termux-setup.sh     # 설치 (처음 한 번)
   nano .env                         # GEMINI_API_KEY 입력 → Ctrl+O, Enter → Ctrl+X
   bash scripts/termux-run.sh        # 실행 → 브라우저가 자동으로 열림 (종료: Ctrl+C)
   ```
3. 다음부터는 `cd ai-shortform-video && bash scripts/termux-run.sh`만 실행하면 됩니다.

- 자막 폰트는 안드로이드 시스템 폰트(`/system/fonts`의 Noto CJK 등)를 자동으로 찾습니다.
- 실행 중에는 Termux 절전 해제(wake lock)를 걸어 화면이 꺼져도 영상 생성이 계속됩니다.
- 발열을 줄이려고 씬을 동시에 2개까지만 만듭니다 (`.env`의 `MAX_CONCURRENT_SCENES`).

웹 화면: http://localhost:8000 — 대본 입력, 분위기 선택, 진행 상황, 영상 미리보기·다운로드, 최근 작업 목록

API 문서: http://localhost:8000/docs

## API

### 인증

`.env`의 `API_KEYS`에 키를 넣으면 `/api/v1/*` 요청에 키가 필요합니다. 쉼표로 여러 개를 넣을 수 있어 키를 바꿀 때
새 키를 추가하고 옛 키를 나중에 지우면 됩니다. 비워 두면 인증 없이 실행됩니다 (로컬 개발용).

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"   # 키 생성
```

- 헤더: `X-API-Key: <키>` 또는 `Authorization: Bearer <키>`
- 웹 화면은 서버가 인증을 요구하면 키 입력란을 보여주고, 입력한 키를 그 브라우저에만 저장합니다.
- `/`, `/health`, `/docs`는 공개입니다.

### 영상 링크

완성 영상은 `<video>` 태그로 재생해야 해서 API 키 대신 **서명된 링크**로 엽니다.

- 상태 조회 응답의 `video_url`은 `/videos/{job_id}/{파일}?expires=...&sig=...` 형태이며, `video_url_expires_at`까지만
  열립니다 (기본 1시간, `VIDEO_URL_TTL_SEC`). 서명은 HMAC-SHA256이라 주소나 만료 시각을 바꾸면 403이 됩니다.
- 만료되면 상태를 다시 조회해 새 링크를 받으세요. 웹 화면은 이를 자동으로 처리합니다.
- `URL_SIGNING_SECRET`을 비워 두면 서버가 시작할 때마다 새 비밀키를 만들어, 재시작하면 기존 링크가 모두 무효가 됩니다.

```bash
# 작업 생성 (202 Accepted)
curl -X POST localhost:8000/api/v1/shorts/generate \
  -H "X-API-Key: $API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"script": "하루 10분 투자로 인생이 바뀌는 습관 3가지를 알려드릴게요...", "tone": "energetic", "style": "auto"}'
# → {"job_id": "3f9c...", "status": "QUEUED", "status_url": "/api/v1/shorts/status/3f9c...", ...}

# 상태 조회
curl -H "X-API-Key: $API_KEY" localhost:8000/api/v1/shorts/status/3f9c...
# → {"status": "COMPLETED", "progress": 100, "video_url": "/videos/3f9c.../final_3f9c....mp4?expires=...&sig=...",
#    "video_url_expires_at": "...",
#    "title": "...", "scene_count": 6, "duration_sec": 27.4, "warnings": [], ...}
```

상태: `QUEUED → PLANNING → GENERATING_ASSETS → RENDERING_FINAL → COMPLETED | FAILED`

## Gemini 요금 등급과 모델

- **씬 기획**은 무료 등급으로 됩니다. 기본값은 `gemini-3.6-flash`입니다 (2026-11-29 실제 키로 확인).
  예전 기본값이던 `gemini-flash-latest` 같은 별칭은 없어져서, 모델이 내려가면 "모델을 찾을 수 없습니다(404)"가 납니다.
  그때는 `.env`의 `LLM_MODEL`을 AI Studio 모델 목록에 있는 이름으로 바꾸세요.
  과부하(503) 등으로 계속 실패하면 `LLM_FALLBACK_MODEL`(기본 `gemini-3.5-flash`)로
  한 번 더 시도합니다. 모델이 응답 없이 멈추면 모델당 `LLM_TIMEOUT_SEC`(기본 120초) 뒤에 예비 모델로 넘어가고,
  예비 모델도 응답하지 않으면 작업을 실패로 알립니다.
- **AI 이미지 생성은 무료 등급 한도가 0**이라 결제를 켜야 합니다 (2026년 10월 실제 키로 확인). 결제를 켤 때는 AI Studio에서
  월 지출 한도도 함께 설정하세요.
- **결제 없이도 무료 사진이 들어갑니다.** AI가 씬마다 만든 영어 검색어로 세로 사진을 찾아 넣습니다.
  - **Openverse**: 키가 필요 없습니다. 출처 표기만으로 쓸 수 있는 라이선스(CC0, 퍼블릭 도메인, CC BY)만 검색합니다.
    키 없이 쓰는 대신 요청 횟수 제한이 있습니다.
  - **Pixabay**: [pixabay.com/api/docs](https://pixabay.com/api/docs/)에서 가입하면 바로 받는 키를 `PIXABAY_API_KEY`에 넣습니다.
  - **Pexels**: [pexels.com/api](https://www.pexels.com/api/) 키를 `PEXELS_API_KEY`에 넣습니다.
  - 사진 출처는 상태 조회의 `image_credits`와 웹 화면 영상 아래에 표시됩니다. 영상을 올릴 때 설명란에도 출처를 적어 주세요.
    상업적으로 쓰기 전에 각 서비스의 라이선스를 확인하세요.
- 이미지는 `IMAGE_SOURCES`(기본 `gemini,pexels,pixabay,openverse`) 순서로 시도하고, 키가 없는 서비스는 건너뜁니다.
  한도 초과·키 오류가 난 소스는 1시간 동안 건너뛰어(`IMAGE_SOURCE_COOLDOWN_SEC`) 결제가 꺼진 Gemini에 씬마다 헛된 요청을
  보내지 않습니다. 모두 실패하면 그라디언트 배경을 씁니다.
- **그림 스타일**: 요청의 `style`(웹 화면의 "그림 스타일")로 AI 이미지의 화풍을 고릅니다.
  `auto`(기본, 시네마틱 조명) · `realistic`(실사 사진) · `cinematic` · `anime` · `watercolor`(수채화) · `3d`(3D 애니메이션) · `webtoon`.
  무료 사진(Pexels·Pixabay·Openverse)은 실제 사진이라 스타일이 적용되지 않으며, 그런 씬이 있으면 경고로 알려 줍니다.
- 기본 이미지 모델은 `gemini-3.1-flash-image`입니다. `imagen-`으로 시작하는 모델을 지정하면 Imagen API를 사용합니다.
- 쓸 수 있는 모델 목록 확인:
  `python -c "from google import genai; [print(m.name) for m in genai.Client().models.list()]"`

## 배경음악과 효과음

- **배경음악**: 영상 분위기(활기찬·차분한 등)에 맞는 곡을 [Openverse](https://openverse.org/) 오디오 검색에서 찾아
  나레이션 아래에 작게 깝니다. 키가 필요 없고, 출처 표기만으로 쓸 수 있는 라이선스(CC0, 퍼블릭 도메인, CC BY)만 씁니다.
  나레이션이 나올 때는 음악이 자동으로 작아지고(덕킹), 끝에서 서서히 사라집니다.
  곡을 찾지 못하면 음악 없이 완성하고 경고를 남깁니다.
- **전환 효과음**: 장면이 바뀔 때 '휙' 소리를 넣습니다. 외부 서비스 없이 FFmpeg로 만들어서 항상 동작합니다.
- 음악 출처는 상태 조회의 `audio_credits`와 웹 화면 영상 아래에 표시됩니다. 영상을 올릴 때 설명란에도 적어 주세요.
- 끄기·크기 조절: `BACKGROUND_MUSIC=false`, `TRANSITION_SFX=false`, `MUSIC_VOLUME`(기본 0.15), `SFX_VOLUME`(기본 0.5).

## 설정

모든 설정은 환경변수(.env)로 바꿀 수 있습니다. 전체 목록은 `app/config.py`, 예시는 `.env.example`을 참고하세요.

## 테스트

외부 API 없이 가짜 공급자로 실제 FFmpeg 렌더링까지 검증합니다.

```bash
pip install -r requirements-dev.txt
pytest
```

## 운영 시 참고

- 작업 상태는 프로세스 메모리에 저장되므로 **워커 1개**로 실행하세요. 수평 확장이 필요하면 `JobStore`를 Redis로,
  작업 실행을 Celery/arq 같은 큐로 바꾸면 됩니다 (`ShortsPipeline`은 그대로 재사용 가능).
- 완료된 작업과 파일은 `JOB_TTL_HOURS` 후 자동 삭제됩니다.
- 외부에 공개할 때는 `API_KEYS`를 꼭 설정하고 HTTPS(리버스 프록시) 뒤에서 실행하세요. 키가 평문 헤더로 전송됩니다.
