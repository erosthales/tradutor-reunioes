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

# Vozes neurais do Edge TTS (grátis) para a interpretação, por gênero e idioma
VOICES = {
    "male": {
        "pt": "pt-BR-AntonioNeural",
        "en": "en-US-GuyNeural",
        "es": "es-ES-AlvaroNeural",
        "it": "it-IT-DiegoNeural",
    },
    "female": {
        "pt": "pt-BR-FranciscaNeural",
        "en": "en-US-JennyNeural",
        "es": "es-ES-ElviraNeural",
        "it": "it-IT-ElsaNeural",
    },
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
    voice_gender: str = "male"  # voz da interpretação: "male" ou "female"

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
    keep_days: int = 0          # apaga reuniões salvas há mais de N dias (0 = nunca)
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
        if cfg.api_key:
            # versões antigas guardavam a chave no config.json: move para o cofre do Windows
            if _secret_set(cfg.api_key):
                cfg.save()
        else:
            cfg.api_key = _secret_get() or os.environ.get("GROQ_API_KEY", "") or os.environ.get("OPENAI_API_KEY", "")
        return cfg

    def save(self) -> None:
        data = asdict(self)
        if _secret_set(self.api_key):
            data["api_key"] = ""   # a chave fica no Gerenciador de Credenciais, não no arquivo
        p = config_dir() / "config.json"
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------- chave da API no Gerenciador de Credenciais do Windows ----------
_SERVICE, _USER = "Ponte", "api_key"


def _secret_get() -> str:
    try:
        import keyring
        return keyring.get_password(_SERVICE, _USER) or ""
    except Exception:
        return ""


def _secret_set(value: str) -> bool:
    """Guarda a chave no cofre do sistema. Retorna False se não houver cofre disponível."""
    try:
        import keyring
        if value:
            keyring.set_password(_SERVICE, _USER, value)
        else:
            try:
                keyring.delete_password(_SERVICE, _USER)
            except Exception:
                pass
        return True
    except Exception:
        return False


def safe_base_url(url: str) -> str:
    """Só aceita HTTPS (a chave viajaria aberta em HTTP), exceto servidores locais."""
    from urllib.parse import urlparse
    u = urlparse((url or "").strip())
    if u.scheme == "https" and u.hostname:
        return url.strip()
    if u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1"):
        return url.strip()
    raise ValueError("A URL da API precisa começar com https:// (por segurança da sua chave).")
