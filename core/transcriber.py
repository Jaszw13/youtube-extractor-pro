"""
YouTube Extractor Pro - 語音轉錄管理器
封裝 Whisper 模型加載和轉錄邏輯
支持懶加載、模型緩存、語言設置
"""

import os
from pathlib import Path
from typing import Optional

from config import WHISPER_MODEL_SIZE, WHISPER_MODEL_DIR
from core import logger, normalize_lang

# ─── Whisper 模型懶加載 ────────────────────────────────
_whisper_model = None
_whisper_model_size = None

def get_whisper_model(model_size: Optional[str] = None):
    """
    獲取 Whisper 模型（懶加載，單例模式）
    首次調用時下載/加載模型，後續調用返回緩存
    """
    global _whisper_model, _whisper_model_size

    size = model_size or WHISPER_MODEL_SIZE

    if _whisper_model is not None and _whisper_model_size == size:
        logger.info(f"使用緩存的 Whisper 模型: {size}")
        return _whisper_model

    logger.info(f"正在加載 Whisper 模型: {size} ...")
    try:
        import whisper

        # 設置模型下載目錄（如果指定）
        if WHISPER_MODEL_DIR:
            os.environ["XDG_CACHE_HOME"] = str(WHISPER_MODEL_DIR)

        _whisper_model = whisper.load_model(size)
        _whisper_model_size = size
        logger.info(f"✅ Whisper 模型加載完成: {size}")
        return _whisper_model

    except Exception as e:
        logger.error(f"❌ Whisper 模型加載失敗: {e}")
        raise

def unload_whisper_model():
    """卸載 Whisper 模型（釋放內存）"""
    global _whisper_model, _whisper_model_size
    if _whisper_model is not None:
        del _whisper_model
        _whisper_model = None
        _whisper_model_size = None
        logger.info("Whisper 模型已卸載")

class Transcriber:
    """
    語音轉錄器
    封裝 Whisper 轉錄邏輯，提供統一接口
    """

    def __init__(self, model_size: Optional[str] = None):
        self.model_size = model_size or WHISPER_MODEL_SIZE
        self.model = None

    def _ensure_model(self):
        """確保模型已加載"""
        if self.model is None:
            self.model = get_whisper_model(self.model_size)

    def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        model_size: Optional[str] = None,
    ) -> str:
        """
        將音頻文件轉錄為文本
        返回轉錄文本
        """
        if model_size:
            self.model_size = model_size

        self._ensure_model()

        lang = normalize_lang(language) if language else None
        lang_msg = f" ({lang})" if lang else " (自動偵測)"

        logger.info(f"開始轉錄: {audio_path.name}{lang_msg}")

        try:
            result = self.model.transcribe(
                str(audio_path),
                language=lang,
                fp16=False,  # CPU 模式不使用 fp16
            )

            text = result["text"].strip()
            logger.info(f"轉錄完成: {len(text)} 字符")
            return text

        except Exception as e:
            logger.error(f"轉錄失敗: {e}")
            raise

    def save_transcription(
        self,
        text: str,
        output_path: Path,
        video_title: str,
    ) -> Path:
        """
        保存轉錄文本到文件
        返回文件路徑
        """
        output_path.write_text(text, encoding="utf-8")
        logger.info(f"轉錄文件已保存: {output_path.name}")
        return output_path

    def transcribe_and_save(
        self,
        audio_path: Path,
        output_dir: Path,
        video_title: str,
        language: Optional[str] = None,
    ) -> Path:
        """
        完整流程：轉錄 + 保存
        返回保存的文件路徑
        """
        text = self.transcribe(audio_path, language)
        output_path = output_dir / f"{video_title}_transcription.txt"
        return self.save_transcription(text, output_path, video_title)

# ─── 便捷函數（向後兼容）────────────────────────────
def transcribe_audio(
    audio_path: Path,
    language: Optional[str] = None,
    model_size: Optional[str] = None,
) -> str:
    """便捷函數：轉錄音頻"""
    t = Transcriber(model_size)
    return t.transcribe(audio_path, language)
