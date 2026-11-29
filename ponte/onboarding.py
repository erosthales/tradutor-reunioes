"""Tela de boas-vindas: aparece na primeira vez e guia a chave do Groq e o VB-Cable."""
import threading
import tkinter as tk
import webbrowser
from tkinter import ttk

from . import audio
from .ai import check_key
from .config import LANGS

GROQ_KEYS_URL = "https://console.groq.com/keys"
VBCABLE_URL = "https://vb-audio.com/Cable/"
OK, ERR, INFO = "#1a7f37", "#c62828", "#555"


class Welcome(tk.Toplevel):
    """Assistente em 3 passos. Chama on_done(cfg) ao concluir."""

    def __init__(self, master, cfg, on_done=None):
        super().__init__(master)
        self.cfg = cfg
        self.on_done = on_done
        self.key_ok = False
        self.title("Bem-vindo ao Ponte")
        self.geometry("560x460")
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self._skip)

        self.body = ttk.Frame(self, padding=22)
        self.body.pack(fill="both", expand=True)
        nav = ttk.Frame(self, padding=(22, 0, 22, 18))
        nav.pack(fill="x")
        self.step_lbl = ttk.Label(nav, foreground="#888")
        self.step_lbl.pack(side="left")
        self.b_next = ttk.Button(nav, text="Avançar →", command=self._next)
        self.b_next.pack(side="right")
        self.b_back = ttk.Button(nav, text="← Voltar", command=self._back)
        self.b_back.pack(side="right", padx=8)

        self.v_key = tk.StringVar(value=cfg.api_key)
        self.v_interp = tk.BooleanVar(value=cfg.interpreter)
        self.v_lang = tk.StringVar(value=LANGS.get(cfg.meeting_lang, "English"))
        self.step = 0
        self.pages = [self._page_key, self._page_cable, self._page_done]
        self._show()
        self.grab_set()
        self.focus_force()

    # ---------- navegação ----------
    def _show(self):
        for w in self.body.winfo_children():
            w.destroy()
        self.step_lbl.configure(text=f"Passo {self.step + 1} de {len(self.pages)}")
        self.b_back.configure(state="normal" if self.step else "disabled")
        self.b_next.configure(text="Concluir ✓" if self.step == len(self.pages) - 1 else "Avançar →")
        self.pages[self.step]()

    def _next(self):
        if self.step == 0 and not self.key_ok:
            self._test_key(then_next=True)
            return
        if self.step == len(self.pages) - 1:
            self._finish()
            return
        self.step += 1
        self._show()

    def _back(self):
        self.step = max(0, self.step - 1)
        self._show()

    def _title(self, text, sub):
        ttk.Label(self.body, text=text, font=("Segoe UI Semibold", 15)).pack(anchor="w")
        ttk.Label(self.body, text=sub, wraplength=500, foreground=INFO, justify="left").pack(anchor="w", pady=(6, 16))

    # ---------- passo 1: chave ----------
    def _page_key(self):
        self._title("1. Sua chave grátis do Groq",
                    "O Ponte usa o Groq para entender e traduzir as falas. A chave é gratuita, "
                    "não pede cartão e fica salva só neste computador.")
        steps = ("① Clique em “Criar chave” e entre com sua conta Google ou GitHub.\n"
                 "② Clique em “Create API Key”, dê qualquer nome e copie a chave (começa com gsk_).\n"
                 "③ Cole abaixo e clique em “Testar”.")
        ttk.Label(self.body, text=steps, justify="left").pack(anchor="w")
        ttk.Button(self.body, text="🌐  Criar chave no Groq",
                   command=lambda: webbrowser.open(GROQ_KEYS_URL)).pack(anchor="w", pady=12)
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        self.e_key = ttk.Entry(row, textvariable=self.v_key, show="•")
        self.e_key.pack(side="left", fill="x", expand=True)
        self.b_test = ttk.Button(row, text="Testar", command=self._test_key)
        self.b_test.pack(side="left", padx=(8, 0))
        self.key_msg = ttk.Label(self.body, text="", wraplength=500)
        self.key_msg.pack(anchor="w", pady=10)
        self.v_key.trace_add("write", lambda *a: self._key_changed())
        if self.key_ok:
            self.key_msg.configure(text="✓ Chave válida!", foreground=OK)

    def _key_changed(self):
        self.key_ok = False

    def _test_key(self, then_next=False):
        self.key_msg.configure(text="Testando…", foreground=INFO)
        self.b_test.configure(state="disabled")
        key, url = self.v_key.get().strip(), self.cfg.base_url

        box = []
        threading.Thread(target=lambda: box.append(check_key(key, url)), daemon=True).start()

        def poll():  # o Tk só pode ser tocado pela thread principal
            if not self.winfo_exists():
                return
            if box:
                self._key_result(*box[0], then_next)
            else:
                self.after(100, poll)
        self.after(100, poll)

    def _key_result(self, ok, msg, then_next):
        if not self.winfo_exists():
            return
        self.key_ok = ok
        if self.step == 0:
            self.b_test.configure(state="normal")
            self.key_msg.configure(text=("✓ " if ok else "✗ ") + msg, foreground=OK if ok else ERR)
        if ok:
            self.cfg.api_key = self.v_key.get().strip()
            self.cfg.save()
            if then_next:
                self._next()

    # ---------- passo 2: VB-Cable ----------
    def _page_cable(self):
        self._title("2. Interpretação da sua voz (opcional)",
                    "Segure o Ctrl direito, fale em português, e os outros ouvem a tradução. "
                    "Para isso o Windows precisa de um microfone virtual gratuito, o VB-Cable. "
                    "Só para ler as legendas e gerar notas, ele não é necessário.")
        ttk.Checkbutton(self.body, text="Quero usar a interpretação da minha voz",
                        variable=self.v_interp, command=self._show).pack(anchor="w")
        if not self.v_interp.get():
            ttk.Label(self.body, text="Tudo bem! Você pode ativar depois na aba Reunião.",
                      foreground=INFO).pack(anchor="w", pady=12)
            return
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=(12, 4))
        ttk.Label(row, text="Os outros vão me ouvir em:").pack(side="left")
        ttk.Combobox(row, textvariable=self.v_lang, values=[v for k, v in LANGS.items() if k != "pt"],
                     state="readonly", width=12).pack(side="left", padx=8)
        if audio.has_vbcable():
            ttk.Label(self.body, text="✓ VB-Cable instalado. Na reunião (Teams, Zoom, Discord…), "
                                      "escolha “CABLE Output” como microfone.",
                      foreground=OK, wraplength=500).pack(anchor="w", pady=12)
            return
        ttk.Label(self.body, text="✗ VB-Cable ainda não instalado.", foreground=ERR).pack(anchor="w", pady=(12, 4))
        steps = ("① Clique em “Baixar VB-Cable” e baixe o arquivo para Windows.\n"
                 "② Extraia o .zip, clique com o botão direito em VBCABLE_Setup_x64\n"
                 "     → “Executar como administrador” → “Install Driver”.\n"
                 "③ Reinicie o computador e abra o Ponte de novo.")
        ttk.Label(self.body, text=steps, justify="left").pack(anchor="w")
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=12)
        ttk.Button(row, text="🌐  Baixar VB-Cable", command=lambda: webbrowser.open(VBCABLE_URL)).pack(side="left")
        ttk.Button(row, text="Verificar de novo", command=self._show).pack(side="left", padx=8)

    # ---------- passo 3: pronto ----------
    def _page_done(self):
        self._title("3. Tudo pronto!", "Faça um teste rápido para ver funcionando:")
        lines = ["① Clique em “Iniciar” na tela principal.",
                 "② Toque um vídeo em inglês, espanhol ou italiano (YouTube, por exemplo).",
                 "③ A tradução aparece na janela flutuante — só você a vê, nem ao compartilhar a tela."]
        if self.v_interp.get():
            if audio.has_vbcable():
                lines.append("④ Para falar traduzido: segure o Ctrl direito, fale e solte.")
            else:
                lines.append("④ A interpretação fica disponível depois que você instalar o VB-Cable.")
        ttk.Label(self.body, text="\n".join(lines), justify="left", wraplength=500).pack(anchor="w")
        ttk.Label(self.body, text="Você pode rever estes passos em Configuração → “Assistente inicial”.",
                  foreground=INFO).pack(anchor="w", pady=18)

    # ---------- fim ----------
    def _finish(self):
        c = self.cfg
        c.interpreter = bool(self.v_interp.get()) and audio.has_vbcable()
        c.meeting_lang = {v: k for k, v in LANGS.items()}.get(self.v_lang.get(), c.meeting_lang)
        c.onboarded = True
        c.save()
        self.grab_release()
        self.destroy()
        if self.on_done:
            self.on_done(c)

    def _skip(self):
        self.grab_release()
        self.destroy()
        if self.on_done:
            self.on_done(self.cfg)
