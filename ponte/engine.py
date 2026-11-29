"""Orquestra a sessão: captura -> transcrição -> tradução -> legendas/notas, e o intérprete."""
import logging
import queue
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

from . import audio
from .ai import AI, synthesize


@dataclass
class Line:
    ts: datetime
    speaker: str        # "Reunião" ou "Eu"
    lang: str
    original: str
    translation: str = ""


@dataclass
class Transcript:
    lines: list = field(default_factory=list)
    started: datetime = field(default_factory=datetime.now)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def add(self, line: Line) -> None:
        with self.lock:
            self.lines.append(line)

    def as_text(self) -> str:
        with self.lock:
            return "\n".join(f"[{l.ts:%H:%M:%S}] {l.speaker}: {l.original}" for l in self.lines)

    def recent(self, n: int = 4) -> list[str]:
        with self.lock:
            return [l.original for l in self.lines[-n:]]


class Session:
    """Uma reunião. `events` recebe tuplas para a interface: ("line", Line) | ("status", str) | ("ptt", bool)."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.events: queue.Queue = queue.Queue()
        self.ai = AI(cfg, on_status=lambda m: self.events.put(("status", m)))
        self.transcript = Transcript()
        self.segments: queue.Queue = queue.Queue()
        self.threads: list = []
        self.running = False
        self.interpreter = None

    # ---------- ciclo de vida ----------
    def start(self) -> None:
        self.running = True
        err = lambda m: self.events.put(("status", m))
        if self.cfg.subtitles or self.cfg.notes:
            lb = audio.Listener(audio.get_loopback(self.cfg.loopback_device),
                                lambda s: self.segments.put(("Reunião", s)), self.cfg, err)
            self.threads.append(lb)
            if self.cfg.transcribe_my_mic and not self.cfg.interpreter:
                mic = audio.Listener(audio.get_mic(self.cfg.mic_device),
                                     lambda s: self.segments.put(("Eu", s)), self.cfg, err)
                self.threads.append(mic)
        worker = threading.Thread(target=self._worker, daemon=True)
        self.threads.append(worker)
        if self.cfg.interpreter:
            self.interpreter = Interpreter(self)
            self.threads.append(self.interpreter)
        for t in self.threads:
            t.start()
        self.events.put(("status", "Ouvindo…"))

    def stop(self) -> None:
        self.running = False
        for t in self.threads:
            if hasattr(t, "stop"):
                t.stop()
        self.segments.put(None)
        self.events.put(("status", "Parado"))

    # ---------- transcrição + tradução ----------
    def _worker(self) -> None:
        while True:
            item = self.segments.get()
            if item is None:
                break
            if self.segments.qsize() > 3:
                self.events.put(("status", f"Atrasado: {self.segments.qsize()} trechos na fila (limite gratuito)"))
            speaker, seg = item
            # Plano gratuito: se houver fila, junta trechos do mesmo falante num só pedido
            batch = [seg]
            while not self.segments.empty() and sum(len(b) for b in batch) < 20 * audio.SR:
                nxt = self.segments.queue[0]
                if nxt is None or nxt[0] != speaker:
                    break
                batch.append(self.segments.get()[1])
            if len(batch) > 1:
                gap = np.zeros(int(0.25 * audio.SR), dtype=np.float32)
                seg = np.concatenate([x for b in batch for x in (b, gap)])
            try:
                self._process(speaker, seg)
            except Exception as e:
                logging.exception("Transcrição")
                self.events.put(("status", f"Erro: {e}"))

    def _process(self, speaker: str, seg: np.ndarray) -> None:
        hint = self.cfg.my_lang if speaker == "Eu" else None
        text, lang = self.ai.transcribe(seg, hint)
        if not text:
            return
        line = Line(datetime.now(), speaker, lang, text)
        if self.cfg.subtitles and lang != self.cfg.subtitle_lang and speaker != "Eu":
            try:
                line.translation = self.ai.translate(text, self.cfg.subtitle_lang, self.transcript.recent(1))
            except Exception as e:
                logging.warning("Tradução falhou: %s", e)
                line.translation = "[sem tradução] " + text
        self.transcript.add(line)
        self.events.put(("line", line))


class Interpreter(threading.Thread):
    """Segure a tecla e fale: sua fala é traduzida e tocada no microfone virtual (VB-Cable).

    Fora disso, sua voz original é repassada ao cabo (se `passthrough` estiver ligado),
    então o Teams/Zoom/Discord pode usar sempre o "CABLE Output" como microfone.
    """

    BLOCK = 960  # 20 ms a 48 kHz

    def __init__(self, session: Session):
        super().__init__(daemon=True)
        self.s = session
        self.cfg = session.cfg
        self.stop_evt = threading.Event()
        self.ptt = False
        self.heard = False
        self.seg_lock = threading.Lock()
        self.seg = None
        self.jobs: queue.Queue = queue.Queue()
        self.tts = np.zeros(0, dtype=np.float32)
        self.tts_lock = threading.Lock()
        threading.Thread(target=self._job_worker, daemon=True).start()

    def stop(self) -> None:
        self.stop_evt.set()
        self.jobs.put(None)

    # ---------- tecla ----------
    def _down(self, _=None):
        if not self.ptt:
            with self.seg_lock:
                # Cada pausa curta (~0,45 s) fecha uma frase, que já segue para tradução
                self.seg = audio.Segmenter(self._enqueue, silence_ms=450, max_s=8.0, min_voiced_s=0.2)
            self.heard = False
            self.ptt = True
            self.s.events.put(("ptt", True))
            self.s.events.put(("status", "Gravando sua fala…"))

    def _up(self, _=None):
        if self.ptt:
            self.ptt = False
            with self.seg_lock:
                if self.seg:
                    self.seg.flush()
                self.seg = None
            self.s.events.put(("ptt", False))
            if not self.heard:
                self.s.events.put(("status", "Não captei sua voz: fale enquanto segura a tecla "
                                             "ou confira o microfone na Configuração"))

    def _feed(self, block48: np.ndarray) -> None:
        with self.seg_lock:
            if self.seg:
                self.seg.feed(audio.resample(block48, audio.CAP_SR, audio.SR))

    def _enqueue(self, seg: np.ndarray) -> None:
        self.heard = True
        self.jobs.put((time.perf_counter(), seg))

    # ---------- fala -> tradução -> voz (em ordem) ----------
    def _job_worker(self) -> None:
        while True:
            job = self.jobs.get()
            if job is None:
                break
            t_cut, seg = job
            self.s.events.put(("status", "Traduzindo sua fala…"))
            try:
                t0 = time.perf_counter()
                text, _ = self.s.ai.transcribe(seg, self.cfg.my_lang)
                t1 = time.perf_counter()
                if not text:
                    continue
                out = text if self.cfg.meeting_lang == self.cfg.my_lang else \
                    self.s.ai.translate(text, self.cfg.meeting_lang, self.s.transcript.recent(2))
                t2 = time.perf_counter()
                line = Line(datetime.now(), "Eu", self.cfg.my_lang, text, out)
                self.s.transcript.add(line)
                self.s.events.put(("line", line))
                voice = synthesize(out, self.cfg.meeting_lang, audio.CAP_SR, self.cfg.voice_gender)
                t3 = time.perf_counter()
                with self.tts_lock:
                    self.tts = np.concatenate([self.tts, voice])
                self.s.events.put(("status", f"Enviado em {t3 - t_cut:.1f}s (fala {t1 - t0:.1f}s · "
                                             f"tradução {t2 - t1:.1f}s · voz {t3 - t2:.1f}s): {out}"))
            except Exception as e:
                logging.exception("Intérprete")
                self.s.events.put(("status", f"Intérprete: {e}"))

    def run(self) -> None:
        try:
            self._run()
        except Exception as e:
            logging.exception("Intérprete")
            self.s.events.put(("status", f"Intérprete parou: {e}"))

    def _run(self) -> None:
        audio.init_com()
        key_down = hotkey_reader(self.cfg.hotkey)
        mic = audio.get_mic(self.cfg.mic_device)
        try:
            cable = audio.get_speaker(self.cfg.cable_device or "CABLE Input")
        except RuntimeError:
            raise RuntimeError("microfone virtual 'CABLE Input' não encontrado. Instale o VB-Cable "
                               "(vb-audio.com/Cable) e reinicie o PC.")
        self.s.events.put(("status", f"Intérprete pronto: segure '{self.cfg.hotkey}' e fale "
                                     f"(microfone: {mic.name})"))
        silence = np.zeros(self.BLOCK, dtype=np.float32)
        with mic.recorder(samplerate=audio.CAP_SR, channels=1, blocksize=self.BLOCK) as r, \
                cable.player(samplerate=audio.CAP_SR, channels=1, blocksize=self.BLOCK) as p:
            while not self.stop_evt.is_set():
                block = audio.to_mono(r.record(numframes=self.BLOCK)).astype(np.float32)
                pressed = key_down()
                if pressed and not self.ptt:
                    self._down()
                elif not pressed and self.ptt:
                    self._up()
                if self.ptt:
                    self._feed(block)
                with self.tts_lock:
                    if len(self.tts):
                        out, self.tts = self.tts[:self.BLOCK], self.tts[self.BLOCK:]
                        if len(out) < self.BLOCK:
                            out = np.pad(out, (0, self.BLOCK - len(out)))
                    elif self.cfg.passthrough and not self.ptt:
                        out = block
                    else:
                        out = silence
                p.play(out)


# Teclas aceitas para "segure para falar" (códigos de tecla virtual do Windows)
HOTKEYS = {
    "right ctrl": 0xA3, "left ctrl": 0xA2, "right alt": 0xA5, "right shift": 0xA1,
    "f8": 0x77, "f9": 0x78, "f10": 0x79, "pause": 0x13, "scroll lock": 0x91,
}


def hotkey_reader(name: str):
    """Retorna uma função que diz se a tecla está pressionada AGORA.

    Consulta só esta tecla a cada 20 ms (GetAsyncKeyState). Não instala gancho de
    teclado, então o app nunca vê o que você digita em outros programas.
    """
    vk = HOTKEYS.get((name or "").strip().lower())
    if vk is None:
        raise RuntimeError(f"tecla '{name}' não suportada. Use: {', '.join(HOTKEYS)}")
    import ctypes
    get = ctypes.windll.user32.GetAsyncKeyState
    return lambda: bool(get(vk) & 0x8000)
