"""Configuração persistente do Ponte (salva em %APPDATA%/Ponte/config.json)."""
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

LANGS = {
    "pt": "Português",
    "en": "English",
    "es": "Español",
    "it": "Italiano",
}

# Vozes neurais do Edge TTS (grátis) para a interpretação
VOICES = {
    "pt": "pt-BR-AntonioNeural",
    "en": "en-US-GuyNeural",
    "es": "es-ES-AlvaroNeural",
    "it": "it-IT-DiegoNeural",
}


def config_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    d = Path(base) / "Ponte"
    d.mkdir(parents=True, exist_ok=True)
    return d


CONFIG_VERSION = 2
# Ajustes de áudio/legenda que mudaram de padrão: versões antigas da config são atualizadas
_RETUNED = {"max_segment_s", "silence_ms", "overlay_font", "overlay_lines"}


@dataclass
class Config:
    version: int = CONFIG_VERSION
    # Provedor (qualquer API compatível com OpenAI). Padrão: Groq.
    api_key: str = ""
    base_url: str = "https://api.groq.com/openai/v1"
    stt_model: str = "whisper-large-v3-turbo"
    llm_model: str = "openai/gpt-oss-120b"       # notas (qualidade)
    fast_llm_model: str = "openai/gpt-oss-20b"   # tradução ao vivo (velocidade)
    reasoning_effort: str = "low"  # deixe "" para modelos sem raciocínio (ex.: gpt-4o-mini)

    # Idiomas
    subtitle_lang: str = "pt"   # idioma em que você lê as legendas e as notas
    my_lang: str = "pt"         # idioma em que você fala
    meeting_lang: str = "en"    # idioma para o qual sua fala é interpretada

    # Primeira configuração concluída (tela de boas-vindas)
    onboarded: bool = False

    # Funções
    subtitles: bool = True
    interpreter: bool = False
    notes: bool = True
    transcribe_my_mic: bool = False  # transcreve seu microfone o tempo todo nas notas (use com fone)
    passthrough: bool = True         # repassa sua voz original ao cabo quando não estiver traduzindo

    # Dispositivos ("" = padrão do Windows)
    loopback_device: str = ""
    mic_device: str = ""
    cable_device: str = "CABLE Input"

    # Atalho de interpretação (segure para falar)
    hotkey: str = "right ctrl"

    # Ajustes finos
    glossary: str = ""          # termos separados por vírgula (ex.: Enel, BND, Dante, ServiceNow)
    silence_ms: int = 700
    max_segment_s: float = 10.0
    overlay_font: int = 16
    overlay_lines: int = 4
    notes_dir: str = field(default_factory=lambda: str(Path.home() / "Documents" / "Ponte"))

    @classmethod
    def load(cls) -> "Config":
        p = config_dir() / "config.json"
        cfg = cls()
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                old = data.get("version", 1) < CONFIG_VERSION
                for k, v in data.items():
                    if hasattr(cfg, k) and not (old and k in _RETUNED) and k != "version":
                        setattr(cfg, k, v)
            except Exception:
                pass
        if not cfg.api_key:
            cfg.api_key = os.environ.get("GROQ_API_KEY", "") or os.environ.get("OPENAI_API_KEY", "")
        return cfg

    def save(self) -> None:
        p = config_dir() / "config.json"
        p.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
