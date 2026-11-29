"""Janela principal do Ponte."""
import logging
import os
import sys
from pathlib import Path
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from . import notes
from .config import LANGS, Config

LANG_NAMES = list(LANGS.values())
VOICE_NAMES = {"male": "Masculina", "female": "Feminina"}
CODE_BY_NAME = {v: k for k, v in LANGS.items()}


ASSETS = Path(__file__).resolve().parent / "assets"


def set_icon(win) -> None:
    """Ícone da janela e da barra de tarefas."""
    try:
        if sys.platform == "win32":
            import ctypes  # agrupa na barra de tarefas com o ícone do Ponte, não o do Python
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Ponte.TradutorReunioes")
            win.iconbitmap(default=str(ASSETS / "icon.ico"))
        else:
            win._ponte_icon = tk.PhotoImage(file=str(ASSETS / "icon.png"))
            win.iconphoto(True, win._ponte_icon)
    except Exception:
        pass


def _has_cable() -> bool:
    from .audio import has_vbcable
    return has_vbcable()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = Config.load()
        self.session = None
        self.overlay = None
        self.title("Ponte — tradutor de reuniões")
        set_icon(self)
        self.geometry("520x640")
        self.minsize(480, 600)
        try:
            ttk.Style(self).theme_use("vista")
        except tk.TclError:
            pass
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._close)
        if not self.cfg.onboarded or not self.cfg.api_key:
            self.after(300, self.show_welcome)
        try:
            n = notes.cleanup_old(self.cfg.notes_dir, self.cfg.keep_days)
            if n:
                self.status.set(f"{n} reunião(ões) antiga(s) apagada(s) (limite de {self.cfg.keep_days} dias)")
        except Exception:
            logging.exception("Limpeza")

    # ---------- interface ----------
    def _build(self):
        pad = dict(padx=10, pady=4)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        # Aba principal
        main = ttk.Frame(nb, padding=8)
        nb.add(main, text="Reunião")
        self.v_sub_lang = self._combo(main, "Legendas e notas em:", self.cfg.subtitle_lang, 0)
        self.v_my_lang = self._combo(main, "Eu falo em:", self.cfg.my_lang, 1)
        self.v_meet_lang = self._combo(main, "Interpretar minha fala para:", self.cfg.meeting_lang, 2)
        ttk.Label(main, text="Voz da interpretação:").grid(row=3, column=0, sticky="w", padx=10, pady=4)
        self.v_voice = tk.StringVar(value=VOICE_NAMES.get(self.cfg.voice_gender, "Masculina"))
        ttk.Combobox(main, textvariable=self.v_voice, values=list(VOICE_NAMES.values()), state="readonly",
                     width=18).grid(row=3, column=1, sticky="w", padx=10, pady=4)

        ttk.Separator(main).grid(row=4, column=0, columnspan=2, sticky="ew", pady=8)
        self.v_subs = self._check(main, "Legendas ao vivo (janela flutuante)", self.cfg.subtitles, 5)
        self.v_interp_lbl = tk.StringVar(value=f"Interpretação da minha voz (segure '{self.cfg.hotkey}')")
        self.v_interp = tk.BooleanVar(value=self.cfg.interpreter)
        ttk.Checkbutton(main, textvariable=self.v_interp_lbl, variable=self.v_interp).grid(
            row=6, column=0, columnspan=2, sticky="w", padx=10, pady=3)
        self.v_notes = self._check(main, "Notas da reunião (transcrição + resumo)", self.cfg.notes, 7)
        self.v_mymic = self._check(main, "Transcrever meu microfone nas notas (use fone)",
                                   self.cfg.transcribe_my_mic, 8)

        btns = ttk.Frame(main)
        btns.grid(row=9, column=0, columnspan=2, pady=14)
        self.b_start = ttk.Button(btns, text="▶  Iniciar", command=self.start, width=16)
        self.b_start.pack(side="left", padx=4)
        self.b_stop = ttk.Button(btns, text="■  Parar", command=self.stop, width=16, state="disabled")
        self.b_stop.pack(side="left", padx=4)

        btns2 = ttk.Frame(main)
        btns2.grid(row=10, column=0, columnspan=2)
        self.b_notes = ttk.Button(btns2, text="📝  Gerar notas", command=self.make_notes, state="disabled")
        self.b_notes.pack(side="left", padx=4)
        ttk.Button(btns2, text="📂  Abrir pasta", command=self.open_folder).pack(side="left", padx=4)
        ttk.Button(btns2, text="Mostrar legendas", command=self.show_overlay).pack(side="left", padx=4)

        self.status = tk.StringVar(value="Pronto")
        ttk.Label(main, textvariable=self.status, foreground="#555", wraplength=440).grid(
            row=11, column=0, columnspan=2, sticky="w", pady=(16, 2))
        self.v_print = tk.BooleanVar(value=False)
        ttk.Checkbutton(main, text="Mostrar as legendas em prints e no compartilhamento de tela",
                        variable=self.v_print, command=self._apply_print).grid(
            row=13, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 0))
        self.usage = tk.StringVar(value="")
        ttk.Label(main, textvariable=self.usage, foreground="#888").grid(row=12, column=0, columnspan=2, sticky="w")
        main.columnconfigure(1, weight=1)

        # Aba de configuração
        st = ttk.Frame(nb, padding=8)
        nb.add(st, text="Configuração")
        self.v_key = self._entry(st, "Chave da API (Groq):", self.cfg.api_key, 0, show="•")
        keyrow = ttk.Frame(st)
        keyrow.grid(row=1, column=1, sticky="w", padx=10)
        ttk.Button(keyrow, text="Testar chave", command=self._test_key).pack(side="left")
        self.key_msg = ttk.Label(keyrow, text="Grátis em console.groq.com/keys", foreground="#888", wraplength=230)
        self.key_msg.pack(side="left", padx=8)
        self.v_url = self._entry(st, "URL da API:", self.cfg.base_url, 2)
        self.v_stt = self._entry(st, "Modelo de fala:", self.cfg.stt_model, 3)
        self.v_llm = self._entry(st, "Modelo de tradução:", self.cfg.llm_model, 4)
        self.v_reason = self._entry(st, "Esforço de raciocínio:", self.cfg.reasoning_effort, 5)
        self.v_gloss = self._entry(st, "Glossário (vírgulas):", self.cfg.glossary, 6)
        from .engine import HOTKEYS
        ttk.Label(st, text="Tecla do intérprete:").grid(row=7, column=0, sticky="w", padx=10, pady=4)
        self.v_hotkey = tk.StringVar(value=self.cfg.hotkey)
        ttk.Combobox(st, textvariable=self.v_hotkey, values=list(HOTKEYS), state="readonly").grid(
            row=7, column=1, sticky="ew", padx=10, pady=4)

        devs = self._devices()
        self.v_loop = self._combo_free(st, "Saída a ouvir:", self.cfg.loopback_device, devs["speakers"], 8)
        self.v_mic = self._combo_free(st, "Microfone:", self.cfg.mic_device, devs["mics"], 9)
        self.v_cable = self._combo_free(st, "Microfone virtual:", self.cfg.cable_device, devs["speakers"], 10)
        ttk.Label(st, text="Vazio = padrão do Windows. Microfone virtual: instale o VB-Cable e\n"
                           "escolha 'CABLE Output' como microfone no Teams/Zoom/Discord.",
                  foreground="#888").grid(row=11, column=0, columnspan=2, sticky="w", padx=10, pady=6)
        self.v_pass = self._check(st, "Repassar minha voz original quando não estiver traduzindo",
                                  self.cfg.passthrough, 12)
        self.v_dir = self._entry(st, "Pasta das notas:", self.cfg.notes_dir, 13)
        self.v_keep = self._entry(st, "Apagar reuniões após (dias, 0 = nunca):", str(self.cfg.keep_days), 14)
        bot = ttk.Frame(st)
        bot.grid(row=16, column=0, columnspan=2, sticky="ew", padx=10, pady=10)
        ttk.Button(bot, text="Assistente inicial", command=self.show_welcome).pack(side="left")
        ttk.Button(bot, text="Salvar", command=self._save).pack(side="right")
        st.columnconfigure(1, weight=1)

    def _combo(self, parent, label, code, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        v = tk.StringVar(value=LANGS.get(code, LANG_NAMES[0]))
        ttk.Combobox(parent, textvariable=v, values=LANG_NAMES, state="readonly", width=18).grid(
            row=row, column=1, sticky="w", padx=10, pady=4)
        return v

    def _combo_free(self, parent, label, value, values, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        v = tk.StringVar(value=value)
        ttk.Combobox(parent, textvariable=v, values=[""] + values).grid(
            row=row, column=1, sticky="ew", padx=10, pady=4)
        return v

    def _check(self, parent, label, value, row):
        v = tk.BooleanVar(value=value)
        ttk.Checkbutton(parent, text=label, variable=v).grid(row=row, column=0, columnspan=2, sticky="w", padx=10, pady=3)
        return v

    def _entry(self, parent, label, value, row, show=None):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        v = tk.StringVar(value=value)
        ttk.Entry(parent, textvariable=v, show=show).grid(row=row, column=1, sticky="ew", padx=10, pady=4)
        return v

    def _devices(self):
        try:
            from .audio import list_devices
            return list_devices()
        except Exception:
            return {"speakers": [], "mics": []}

    def _save(self, quiet=False):
        c = self.cfg
        c.subtitle_lang = CODE_BY_NAME[self.v_sub_lang.get()]
        c.my_lang = CODE_BY_NAME[self.v_my_lang.get()]
        c.meeting_lang = CODE_BY_NAME[self.v_meet_lang.get()]
        c.voice_gender = {v: k for k, v in VOICE_NAMES.items()}.get(self.v_voice.get(), "male")
        c.subtitles, c.interpreter = self.v_subs.get(), self.v_interp.get()
        c.notes, c.transcribe_my_mic = self.v_notes.get(), self.v_mymic.get()
        c.api_key, c.base_url = self.v_key.get().strip(), self.v_url.get().strip()
        c.stt_model, c.llm_model = self.v_stt.get().strip(), self.v_llm.get().strip()
        c.reasoning_effort, c.glossary = self.v_reason.get().strip(), self.v_gloss.get().strip()
        c.hotkey = self.v_hotkey.get().strip() or "right ctrl"
        self.v_interp_lbl.set(f"Interpretação da minha voz (segure '{c.hotkey}')")
        c.loopback_device, c.mic_device = self.v_loop.get().strip(), self.v_mic.get().strip()
        c.cable_device, c.passthrough = self.v_cable.get().strip(), self.v_pass.get()
        c.notes_dir = self.v_dir.get().strip() or c.notes_dir
        try:
            c.keep_days = max(0, int(self.v_keep.get().strip() or 0))
        except ValueError:
            c.keep_days = 0
        c.save()
        if not quiet:
            self.status.set("Configuração salva")

    # ---------- boas-vindas ----------
    def show_welcome(self):
        from .onboarding import Welcome
        self._save(quiet=True)
        Welcome(self, self.cfg, on_done=self._after_welcome)

    def _after_welcome(self, cfg):
        self.v_key.set(cfg.api_key)
        self.v_interp.set(cfg.interpreter)
        self.v_meet_lang.set(LANGS.get(cfg.meeting_lang, LANG_NAMES[1]))
        self.status.set("Pronto — clique em Iniciar" if cfg.api_key else "Falta a chave da API (aba Configuração)")

    def _test_key(self):
        from .ai import check_key
        self.key_msg.configure(text="Testando…", foreground="#555")
        key, url = self.v_key.get().strip(), self.v_url.get().strip()

        box = []
        threading.Thread(target=lambda: box.append(check_key(key, url)), daemon=True).start()

        def poll():
            if not box:
                self.after(100, poll)
                return
            ok, msg = box[0]
            self.key_msg.configure(text=("✓ " if ok else "✗ ") + msg, foreground="#1a7f37" if ok else "#c62828")
        self.after(100, poll)

    # ---------- ações ----------
    def start(self):
        self._save(quiet=True)
        if not self.cfg.api_key:
            messagebox.showwarning("Ponte", "Informe a chave da API na aba Configuração.\n"
                                            "É grátis em console.groq.com/keys")
            return
        if self.cfg.interpreter and self.cfg.cable_device.lower().startswith("cable") and not _has_cable():
            open_page = messagebox.askyesno(
                "Ponte", "A interpretação da sua voz precisa do VB-Cable, que ainda não está instalado.\n\n"
                         "As legendas e as notas vão funcionar normalmente.\n\n"
                         "Abrir a página de download do VB-Cable?")
            if open_page:
                import webbrowser
                webbrowser.open("https://vb-audio.com/Cable/")
            self.cfg.interpreter = False
            self.v_interp.set(False)
        from .engine import Session
        try:
            self.session = Session(self.cfg)
            self.session.start()
        except Exception as e:
            messagebox.showerror("Ponte", f"Não foi possível iniciar:\n{e}")
            self.session = None
            return
        if self.cfg.subtitles:
            self.show_overlay()
        self.b_start.configure(state="disabled")
        self.b_stop.configure(state="normal")
        self.b_notes.configure(state="normal")
        self._poll()

    def stop(self):
        if self.session:
            self.session.stop()
            self._autosave()
        self.b_start.configure(state="normal")
        self.b_stop.configure(state="disabled")

    def show_overlay(self):
        from .overlay import Overlay
        if self.overlay is None or not self.overlay.winfo_exists():
            self.overlay = Overlay(self, self.cfg)
        self.overlay.deiconify()
        self._apply_print()

    def _apply_print(self):
        """Por padrão a legenda fica oculta em prints; esta opção libera (não fica salva)."""
        if self.overlay is not None and self.overlay.winfo_exists():
            want_hidden = not self.v_print.get()
            if self.overlay.capture_hidden != want_hidden:
                self.overlay._toggle_capture()

    def _poll(self):
        s = self.session
        if not s:
            return
        n = 0
        while not s.events.empty() and n < 50:
            kind, data = s.events.get()
            n += 1
            if kind == "line":
                if self.overlay and self.overlay.winfo_exists():
                    self.overlay.push(data)
                if len(s.transcript.lines) % 10 == 0:
                    self._autosave()
            elif kind == "status":
                self.status.set(data)
            elif kind == "ptt" and self.overlay and self.overlay.winfo_exists():
                self.overlay.ptt(data)
        u = s.ai.usage
        self.usage.set(f"{len(s.transcript.lines)} falas • {u.requests} pedidos • "
                       f"custo de referência (se fosse pago): US$ {u.cost_usd():.3f}")
        self.after(150, self._poll)

    def _autosave(self):
        if self.session and self.cfg.notes and self.session.transcript.lines:
            try:
                notes.save_transcript(self.cfg.notes_dir, self.session.transcript)
            except Exception:
                pass

    def make_notes(self):
        s = self.session
        if not s or not s.transcript.lines:
            messagebox.showinfo("Ponte", "Ainda não há falas transcritas.")
            return
        self.status.set("Gerando notas…")
        self.b_notes.configure(state="disabled")

        def work():
            try:
                md = s.ai.meeting_notes(s.transcript.as_text(), self.cfg.subtitle_lang)
                d = notes.save_notes(self.cfg.notes_dir, s.transcript, md)
                self.after(0, lambda: self.status.set(f"Notas salvas em {d}"))
                self.after(0, lambda: os.startfile(d) if hasattr(os, "startfile") else None)
            except Exception as e:
                msg = f"Erro ao gerar notas: {e}"
                self.after(0, lambda: self.status.set(msg))
            finally:
                self.after(0, lambda: self.b_notes.configure(state="normal"))

        threading.Thread(target=work, daemon=True).start()

    def open_folder(self):
        os.makedirs(self.cfg.notes_dir, exist_ok=True)
        if hasattr(os, "startfile"):
            os.startfile(self.cfg.notes_dir)

    def _close(self):
        self.stop()
        self.destroy()


def main():
    import logging
    import sys
    from .config import config_dir
    log = config_dir() / "ponte.log"
    logging.basicConfig(filename=log, level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    sys.excepthook = lambda *a: logging.error("Erro", exc_info=a)
    threading.excepthook = lambda a: logging.error("Erro na thread", exc_info=(a.exc_type, a.exc_value, a.exc_traceback))
    App().mainloop()
