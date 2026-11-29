"""Janela flutuante de legendas: sempre no topo, semitransparente e invisível no compartilhamento de tela."""
import sys
import tkinter as tk


class Overlay(tk.Toplevel):
    IDLE = "  Ponte  •  arraste aqui para mover"

    def __init__(self, master, cfg):
        super().__init__(master)
        self.cfg = cfg
        self.show_original = True
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.88)
        self.configure(bg="#111")
        w, h = 900, 40 + cfg.overlay_lines * (cfg.overlay_font * 3)
        sw, shh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{shh - h - 80}")

        bar = tk.Frame(self, bg="#222", height=22)
        bar.pack(fill="x")
        self.title_lbl = tk.Label(bar, text=self.IDLE,
                                  fg="#888", bg="#222", font=("Segoe UI", 9), anchor="w")
        self.title_lbl.pack(side="left", fill="x", expand=True)
        for txt, cmd in (("✕", self.withdraw), ("A+", lambda: self._font(2)), ("A−", lambda: self._font(-2))):
            tk.Button(bar, text=txt, command=cmd, fg="#ccc", bg="#222", bd=0,
                      activebackground="#333", font=("Segoe UI", 9)).pack(side="right", padx=4)
        self.orig_btn = tk.Button(bar, text="Original: ligado", command=self._toggle, fg="#ccc", bg="#333",
                                  bd=0, activebackground="#444", font=("Segoe UI", 9), padx=6)
        self.orig_btn.pack(side="right", padx=6)
        # Sempre começa oculta no print/compartilhamento; o botão libera só até fechar o app
        self.capture_hidden = True
        self.cap_btn = tk.Button(bar, text="Oculto no print", command=self._toggle_capture, fg="#ccc", bg="#333",
                                 bd=0, activebackground="#444", font=("Segoe UI", 9), padx=6)
        self.cap_btn.pack(side="right", padx=6)

        self.text = tk.Text(self, bg="#111", fg="white", bd=0, wrap="word", padx=14, pady=8,
                            highlightthickness=0, cursor="arrow")
        self.text.pack(fill="both", expand=True)
        self._styles()
        self.text.configure(state="disabled")

        grip = tk.Label(self, text="◢", fg="#555", bg="#111", cursor="size_nw_se" if sys.platform == "win32" else "bottom_right_corner")
        grip.place(relx=1.0, rely=1.0, anchor="se")
        grip.bind("<B1-Motion>", self._resize)

        for wdg in (bar, self.title_lbl):
            wdg.bind("<ButtonPress-1>", self._start_move)
            wdg.bind("<B1-Motion>", self._move)
        for wdg in (self.text, bar, self.title_lbl):
            wdg.bind("<Double-Button-1>", lambda e: (self._toggle(), "break")[1])
        self.lines: list = []
        self.after(200, self._apply_capture)

    def _styles(self):
        f = self.cfg.overlay_font
        self.text.tag_configure("orig", foreground="#9aa", font=("Segoe UI", max(9, f - 6)))
        self.text.tag_configure("tr", foreground="white", font=("Segoe UI Semibold", f))
        self.text.tag_configure("me", foreground="#7fd1ff", font=("Segoe UI Semibold", f))

    def _apply_capture(self):
        """Windows 10 2004+: oculta a janela de prints e de quem vê sua tela no Teams/Zoom."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, 0x11 if self.capture_hidden else 0x0)
        except Exception:
            pass

    def _toggle_capture(self):
        self.capture_hidden = not self.capture_hidden
        self.cap_btn.configure(text="Oculto no print" if self.capture_hidden else "Visível no print",
                               bg="#333" if self.capture_hidden else "#8a5a00")
        self._apply_capture()

    def push(self, line) -> None:
        self.lines = (self.lines + [line])[-30:]   # histórico: role com o mouse para ver
        self._render()

    def ptt(self, active: bool) -> None:
        self.title_lbl.configure(text="  🎙  Gravando sua fala… solte a tecla para traduzir" if active
                                 else self.IDLE,
                                 fg="#ff6b6b" if active else "#888")

    def _render(self):
        t = self.text
        t.configure(state="normal")
        t.delete("1.0", "end")
        for l in self.lines:
            if l.speaker == "Eu":
                t.insert("end", f"Você: {l.translation or l.original}\n", "me")
                continue
            if l.translation and self.show_original:
                t.insert("end", l.original + "\n", "orig")
            t.insert("end", (l.translation or l.original) + "\n", "tr")
        t.see("end")
        t.configure(state="disabled")

    def _toggle(self):
        self.show_original = not self.show_original
        self.orig_btn.configure(text="Original: ligado" if self.show_original else "Original: desligado")
        self._render()

    def _font(self, d):
        self.cfg.overlay_font = max(10, min(40, self.cfg.overlay_font + d))
        self._styles()

    def _start_move(self, e):
        self._dx, self._dy = e.x_root - self.winfo_x(), e.y_root - self.winfo_y()

    def _move(self, e):
        self.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _resize(self, e):
        w = max(300, e.x_root - self.winfo_x())
        h = max(80, e.y_root - self.winfo_y())
        self.geometry(f"{w}x{h}")
