"""Speech-to-Text sử dụng Google Gemini multimodal (google-genai) cho Pipecat.

Kế thừa ``SegmentedSTTService``: Pipecat gom đoạn audio theo VAD thành WAV bytes,
sau đó gọi ``gemini-3.1-flash-lite`` với ``thinking_level='minimal'`` để chép lời
nhanh và chính xác bằng ``GEMINI_API_KEY`` (không cần Google Cloud credentials).
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from google import genai
from google.genai import types
from loguru import logger
from pipecat.frames.frames import ErrorFrame, Frame, TranscriptionFrame
from pipecat.services.settings import STTSettings
from pipecat.services.stt_service import SegmentedSTTService
from pipecat.transcriptions.language import Language
from pipecat.utils.time import time_now_iso8601

DEFAULT_GEMINI_STT_MODEL = "gemini-3.1-flash-lite"


def _transcription_prompt(language: str, hint: str = "") -> str:
    context = f" Ngữ cảnh hội thoại: {hint}." if hint else ""
    if language.lower().startswith("vi"):
        return (
            "Chép lại chính xác nguyên văn lời nói tiếng Việt trong đoạn âm thanh sau."
            f"{context} "
            "Bắt buộc giữ đúng dấu thanh tiếng Việt, không dịch hay chuyển sang tiếng Anh, "
            "không giải thích, không thêm dấu ngoặc hay ký tự thừa. "
            "Nếu chỉ có im lặng, tiếng thở hoặc tiếng ồn không có lời nói rõ ràng "
            "thì trả về chuỗi rỗng."
        )
    return (
        f"Transcribe the speech in language '{language}' verbatim.{context} "
        "Return only the spoken text without commentary. "
        "If there is only silence or background noise, return an empty string."
    )


class GeminiSTTService(SegmentedSTTService):
    """Segmented STT dùng Google Gemini Developer API (``GEMINI_API_KEY``)."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = DEFAULT_GEMINI_STT_MODEL,
        language: Language = Language.VI,
        hint: str = "",
        trailing_silence_secs: float = 0.2,
        ttfs_p99_latency: float = 3.0,
        **kwargs,
    ) -> None:
        super().__init__(
            settings=STTSettings(model=model, language=language),
            trailing_silence_secs=trailing_silence_secs,
            ttfs_p99_latency=ttfs_p99_latency,
            **kwargs,
        )
        self._client = genai.Client(api_key=api_key)
        self._model_name = model
        self._prompt = _transcription_prompt(str(language.value), hint=hint)

    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame | None, None]:
        try:
            await self.start_processing_metrics()
            response = await self._client.aio.models.generate_content(
                model=self._model_name,
                contents=[
                    self._prompt,
                    types.Part.from_bytes(data=audio, mime_type="audio/wav"),
                ],
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    thinking_config=types.ThinkingConfig(thinking_level="minimal"),
                ),
            )
            await self.stop_processing_metrics()

            text = (response.text or "").strip()
            if not text:
                logger.debug("GeminiSTTService: empty transcription (silence/noise)")
                return

            logger.debug("GeminiSTTService transcription: [{}]", text)
            yield TranscriptionFrame(
                text=text,
                user_id=self._user_id,
                timestamp=time_now_iso8601(),
                language=self._settings.language,
                result=response,
            )
        except Exception as exc:
            logger.error("GeminiSTTService error: {}", exc)
            yield ErrorFrame(error=f"Gemini STT error: {exc}")
