"""Captura de áudio (loopback do Windows e microfone) e corte em trechos de fala."""
import io
import threading
import time
import warnings
import wave
from typing import Callable, Optional

import numpy as np

SR = 16000          # taxa enviada ao reconhecimento de fala
CAP_SR = 48000      # taxa de captura/reprodução no Windows
FRAME = 0.03        # 30 ms


def _sc():
    import soundcard as sc  # import tardio: só existe no Windows/macOS/Linux com áudio
    warnings.filterwarnings("ignore", category=sc.SoundcardRuntimeWarning)
    return sc


def list_devices() -> dict:
    sc = _sc()
    return {
        "speakers": [s.name for s in sc.all_speakers()],
        "mics": [m.name for m in sc.all_microphones(include_loopback=False)],
    }


def has_vbcable() -> bool:
    """True se o VB-Cable estiver instalado (aparece a saída 'CABLE Input')."""
    try:
        return any("cable input" in n.lower() for n in list_devices()["speakers"])
    except Exception:
        return False


def get_loopback(name: str = ""):
    sc = _sc()
    spk = _find(sc.all_speakers(), name) if name else sc.default_speaker()
    return sc.get_microphone(id=str(spk.name), include_loopback=True)


def get_mic(name: str = ""):
    sc = _sc()
    return _find(sc.all_microphones(), name) if name else sc.default_microphone()


def get_speaker(name: str):
    sc = _sc()
    return _find(sc.all_speakers(), name)


def _find(devices, name: str):
    name_l = name.lower()
    for d in devices:
        if name_l in d.name.lower():
            return d
    raise RuntimeError(f"Dispositivo de áudio não encontrado: '{name}'")


def init_com() -> None:
    """No Windows, cada thread que usa áudio precisa inicializar o COM."""
    try:
        import ctypes
        ctypes.windll.ole32.CoInitializeEx(None, 0)
    except Exception:
        pass


def to_mono(block: np.ndarray) -> np.ndarray:
    return block.mean(axis=1) if block.ndim == 2 else block


def resample(x: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst or len(x) == 0:
        return x.astype(np.float32)
    n = int(round(len(x) * dst / src))
    t_src = np.linspace(0, 1, len(x), endpoint=False)
    t_dst = np.linspace(0, 1, n, endpoint=False)
    return np.interp(t_dst, t_src, x).astype(np.float32)


def wav_bytes(x: np.ndarray, sr: int = SR) -> bytes:
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


class Segmenter:
    """Junta quadros de 30 ms e entrega um trecho quando há pausa na fala.

    - O limiar se adapta ao ruído de fundo (música, ventilador) e ao volume.
    - Fala contínua sem pausas (comum em vídeos) é cortada no ponto mais
      silencioso perto do limite, e não no meio de uma palavra.
    """

    def __init__(self, on_segment: Callable[[np.ndarray], None], sr: int = SR,
                 silence_ms: int = 700, max_s: float = 12.0, min_voiced_s: float = 0.4):
        self.on_segment = on_segment
        self.sr = sr
        self.frame_len = int(FRAME * sr)
        self.silence_frames = max(1, int(silence_ms / 1000 / FRAME))
        self.max_frames = max(10, int(max_s / FRAME))
        self.min_voiced = max(1, int(min_voiced_s / FRAME))
        self.noise = 0.002
        self.peak = 0.05
        self.pending = np.zeros(0, dtype=np.float32)
        self.buf: list[np.ndarray] = []
        self.rms: list[float] = []
        self.pre: list[np.ndarray] = []   # ~200 ms antes da fala, para não cortar o início
        self.silent = 0
        self.voiced = 0
        self.speaking = False

    def feed(self, x: np.ndarray) -> None:
        self.pending = np.concatenate([self.pending, x.astype(np.float32)])
        while len(self.pending) >= self.frame_len:
            f, self.pending = self.pending[:self.frame_len], self.pending[self.frame_len:]
            self._frame(f)

    def _threshold(self) -> float:
        # entre o ruído de fundo e o nível típico da fala; piso baixo para áudio baixo
        return max(0.0015, min(self.noise * 2.5, self.noise + 0.15 * (self.peak - self.noise)))

    def _frame(self, f: np.ndarray) -> None:
        rms = float(np.sqrt(np.mean(f * f)) + 1e-9)
        voiced = rms > self._threshold()
        # ruído: segue rápido para baixo, devagar para cima; pico: decai devagar
        self.noise = 0.7 * self.noise + 0.3 * rms if rms < self.noise else 0.995 * self.noise + 0.005 * rms
        self.peak = max(rms, 0.999 * self.peak)
        if self.speaking:
            self.buf.append(f)
            self.rms.append(rms)
            self.silent = 0 if voiced else self.silent + 1
            self.voiced += voiced
            if self.silent >= self.silence_frames:
                self.flush()
            elif len(self.buf) >= self.max_frames:
                self._soft_cut()
        elif voiced:
            self.speaking, self.silent, self.voiced = True, 0, 1
            self.buf = self.pre + [f]
            self.rms = [0.0] * len(self.pre) + [rms]
            self.pre = []
        else:
            self.pre = (self.pre + [f])[-7:]

    def _soft_cut(self) -> None:
        """Corta no quadro mais silencioso dos últimos 40% e continua a partir dele."""
        n = len(self.buf)
        lo = int(n * 0.6)
        cut = lo + int(np.argmin(self.rms[lo:])) + 1
        head, self.buf = self.buf[:cut], self.buf[cut:]
        self.rms = self.rms[cut:]
        self.on_segment(np.concatenate(head))
        self.voiced = sum(1 for r in self.rms if r > self._threshold())

    def flush(self) -> None:
        if self.buf and self.voiced >= self.min_voiced:
            self.on_segment(np.concatenate(self.buf))
        self.buf, self.rms, self.speaking, self.silent, self.voiced = [], [], False, 0, 0


class Listener(threading.Thread):
    """Grava um dispositivo continuamente e envia trechos de fala ao callback."""

    def __init__(self, device, on_segment: Callable[[np.ndarray], None], cfg,
                 on_error: Optional[Callable[[str], None]] = None):
        super().__init__(daemon=True)
        self.device = device
        self.stop_evt = threading.Event()
        self.on_error = on_error
        self.seg = Segmenter(on_segment, silence_ms=cfg.silence_ms, max_s=cfg.max_segment_s)

    def run(self) -> None:
        init_com()
        block = int(CAP_SR * 0.1)
        while not self.stop_evt.is_set():
            try:
                with self.device.recorder(samplerate=CAP_SR, blocksize=block) as rec:
                    while not self.stop_evt.is_set():
                        data = to_mono(rec.record(numframes=block))
                        self.seg.feed(resample(data, CAP_SR, SR))
            except Exception as e:  # dispositivo trocado/desconectado: tenta de novo
                if self.on_error:
                    self.on_error(f"Áudio: {e}")
                time.sleep(1.0)
        self.seg.flush()

    def stop(self) -> None:
        self.stop_evt.set()
