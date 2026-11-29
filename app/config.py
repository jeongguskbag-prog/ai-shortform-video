"""애플리케이션 설정. 모든 값은 환경변수 또는 .env 파일로 덮어쓸 수 있습니다."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- 인증 ---
    api_keys: str = Field(
        default="",
        description="쉼표로 구분한 API 키 목록 (API_KEYS). 비우면 인증을 끕니다.",
    )

    url_signing_secret: str = Field(
        default="",
        description="영상 링크 서명용 비밀키. 비우면 시작할 때마다 새로 만들어져 재시작 시 기존 링크가 무효가 됩니다.",
    )
    video_url_ttl_sec: int = Field(default=3600, ge=60, description="영상 링크 유효 시간(초)")

    # --- 외부 서비스 ---
    gemini_api_key: str | None = Field(default=None, description="Gemini API 키 (GEMINI_API_KEY)")
    # 모델 이름은 자주 바뀌고 내려갑니다. 예전 기본값이던 "-latest" 별칭도 2026-11에 없어져 404가 났습니다.
    # 실제 키로 목록을 확인한 고정 버전을 씁니다 (2026-11-29 확인: 3.6·3.5 Flash 응답, 3.7·3.8은 응답 없이 멈춤).
    llm_model: str = "gemini-3.6-flash"
    # 기본 모델이 과부하(503) 등으로 계속 실패하면 이 모델로 한 번 더 시도합니다. 비우면 사용하지 않습니다.
    llm_fallback_model: str = "gemini-3.5-flash"
    # 씬 기획 모델 하나에 기다리는 최대 시간(초, 재시도 포함). 넘기면 예비 모델로, 예비 모델도 넘기면 작업 실패로 알립니다.
    llm_timeout_sec: float = Field(default=120.0, gt=0)
    # Gemini 이미지 모델(generate_content)과 Imagen 모델(imagen-*, generate_images)을 모두 지원합니다.
    image_model: str = "gemini-3.1-flash-image"
    # 무료 사진 API 키 (선택). 키가 없는 서비스는 건너뜁니다.
    pexels_api_key: str = ""  # https://www.pexels.com/api/
    pixabay_api_key: str = ""  # https://pixabay.com/api/docs/ (가입 후 바로 발급)
    # 이미지를 시도할 순서. 앞의 것이 실패하면 다음 것을 쓰고, 모두 실패하면 그라디언트 배경을 씁니다.
    # openverse는 키 없이 쓸 수 있습니다.
    image_sources: str = "gemini,pexels,pixabay,openverse"
    # 한도 초과·키 오류처럼 다시 해도 안 되는 오류가 난 이미지 소스는 이 시간(초) 동안 건너뜁니다.
    image_source_cooldown_sec: int = Field(default=3600, ge=0)
    # 나레이션 음성을 시도할 순서. Edge가 막히면(403) Gemini 음성, 그다음 Google 번역 음성(gTTS)을 씁니다.
    tts_sources: str = "edge,gemini,gtts"
    tts_voice: str = "ko-KR-SunHiNeural"  # Edge 음성
    tts_rate: str = "+15%"  # Edge 속도 (Google 번역 음성에도 같은 속도를 적용)
    gemini_tts_model: str = "gemini-3.8-flash-tts"
    gemini_tts_voice: str = "Kore"
    # 배경음악: Openverse(키 불필요)에서 영상 분위기에 맞는 곡을 찾아 나레이션 아래에 작게 깝니다.
    # 찾지 못하면 음악 없이 완성합니다.
    background_music: bool = True
    music_volume: float = Field(default=0.15, ge=0, le=1, description="배경음악 크기 (0~1)")
    # 장면이 바뀔 때 '휙' 효과음. 외부 서비스 없이 FFmpeg로 만듭니다.
    transition_sfx: bool = True
    sfx_volume: float = Field(default=0.5, ge=0, le=1, description="전환 효과음 크기 (0~1)")

    # --- 출력 영상 ---
    output_dir: Path = Path("output")
    video_width: int = 720
    video_height: int = 1280
    video_fps: int = 30
    scene_padding_sec: float = Field(default=0.35, ge=0, description="씬 끝에 붙는 여백(초)")
    max_zoom: float = Field(default=1.15, ge=1.0, le=2.0, description="켄 번스 효과 최대 줌 배율")
    font_path: Path | None = Field(default=None, description="자막 폰트 경로. 비우면 한글 폰트를 자동 탐색")
    subtitle_font_size: int = 54
    burn_subtitles: bool = Field(default=False, description="화면 자막을 영상에 입힐지 여부 (기본: 끔, 음성만 사용)")

    # --- 동시성 / 안정성 ---
    max_concurrent_jobs: int = Field(default=2, ge=1)
    max_concurrent_scenes: int = Field(default=3, ge=1)
    max_retries: int = Field(default=3, ge=1)
    ffmpeg_timeout_sec: float = 300.0
    job_ttl_hours: float = Field(default=24.0, gt=0, description="완료된 작업과 파일을 보관하는 시간")

    @field_validator("gemini_api_key", "pexels_api_key", "pixabay_api_key", "api_keys", mode="before")
    @classmethod
    def _drop_comment_values(cls, value, info: ValidationInfo):
        # "KEY=   # 설명"처럼 값 없이 주석만 있으면 .env 파서(버전에 따라)가 주석을 값으로 읽으므로 빈 값으로 봅니다.
        if isinstance(value, str):
            value = value.strip()
            if not value or value.startswith("#"):
                return None if info.field_name == "gemini_api_key" else ""
        return value

    @property
    def api_key_list(self) -> tuple[str, ...]:
        return tuple(k.strip() for k in self.api_keys.split(",") if k.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
