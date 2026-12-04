import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace

import sounddevice as sd
from serial.tools import list_ports

from sous_titres import PRECISE_MODEL, run


class SubtitlesWindow:
    def __init__(self, root):
        self.root = root
        self.events = queue.SimpleQueue()
        self.stop = threading.Event()
        self.worker = None
        self.closing = False
        self.devices = {}
        self.selection = tk.StringVar()
        self.matrix = tk.BooleanVar(value=True)
        self.port = tk.StringVar()
        self.speed = tk.DoubleVar(value=48)
        self.speed_label = tk.StringVar(value="48 px/s")
        self.session = None
        precise_installed = (PRECISE_MODEL / "am" / "final.mdl").is_file()
        self.mode = tk.StringVar(value="Précis" if precise_installed else "Rapide")
        self.status = tk.StringVar(value="Micro arrêté")
        self.live = tk.StringVar()
        self.latest = ""
        root.title("Sous-titres · Ulanzi TC001")
        root.geometry("780x500")
        root.minsize(620, 360)
        root.configure(background="#f1f3f5")

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background="#f1f3f5")
        style.configure("TLabel", background="#f1f3f5", foreground="#243040")
        style.configure("TCheckbutton", background="#f1f3f5")
        style.configure("TButton", padding=(12, 6))
        container = ttk.Frame(root, padding=22)
        container.pack(fill="both", expand=True)
        ttk.Label(container, text="Sous-titres en direct",
                  font=("Segoe UI", 22, "bold")).pack(anchor="w", pady=(0, 16))

        controls = ttk.Frame(container)
        controls.pack(fill="x")
        ttk.Label(controls, text="Micro").pack(side="left", padx=(0, 8))
        self.mic = ttk.Combobox(controls, textvariable=self.selection, state="readonly")
        self.mic.pack(side="left", expand=True, fill="x")
        self.refresh_button = ttk.Button(controls, text="Actualiser", command=self.refresh)
        self.refresh_button.pack(side="left", padx=(8, 0))

        actions = ttk.Frame(container)
        actions.pack(fill="x", pady=(10, 14))
        self.start_button = ttk.Button(actions, text="Démarrer", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="Arrêter", command=self.request_stop,
                                      state="disabled")
        self.stop_button.pack(side="left", padx=8)
        self.matrix_toggle = ttk.Checkbutton(actions, text="Envoyer vers",
                                             variable=self.matrix)
        self.matrix_toggle.pack(side="left", padx=(8, 3))
        self.port_picker = ttk.Combobox(actions, textvariable=self.port, width=8)
        self.port_picker.pack(side="left")
        ttk.Label(actions, text="Transcription").pack(side="left", padx=(8, 5))
        modes = ("Rapide", "Précis") if precise_installed else ("Rapide",)
        self.mode_picker = ttk.Combobox(actions, textvariable=self.mode, values=modes,
                                       width=8, state="readonly")
        self.mode_picker.pack(side="left")

        speed_row = ttk.Frame(container)
        speed_row.pack(fill="x", pady=(0, 14))
        ttk.Label(speed_row, text="Vitesse max. de la matrice").pack(side="left", padx=(0, 10))
        ttk.Scale(speed_row, from_=20, to=76, variable=self.speed,
                  command=self.set_speed).pack(side="left", fill="x", expand=True)
        ttk.Label(speed_row, textvariable=self.speed_label, width=8).pack(side="left", padx=(10, 0))

        live_box = tk.Frame(container, background="#172232")
        live_box.pack(fill="x")
        self.live_label = tk.Label(live_box, textvariable=self.live, anchor="w", justify="left",
                                   bg="#172232", fg="#f4f8fc", font=("Segoe UI", 21),
                                   padx=15, pady=14)
        self.live_label.pack(fill="x")
        live_box.bind("<Configure>", lambda event: self.live_label.configure(
            wraplength=max(1, event.width - 30)))

        history = ttk.Frame(container)
        history.pack(fill="both", expand=True, pady=(10, 8))
        scroll = ttk.Scrollbar(history)
        scroll.pack(side="right", fill="y")
        self.history = tk.Text(history, height=6, wrap="word", borderwidth=0, padx=14,
                               pady=10, font=("Segoe UI", 13), foreground="#243040",
                               state="disabled", yscrollcommand=scroll.set)
        self.history.pack(side="left", fill="both", expand=True)
        scroll.configure(command=self.history.yview)
        ttk.Label(container, textvariable=self.status, wraplength=480).pack(anchor="w")
        self.refresh()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(40, self.poll)

    def refresh(self):
        current = self.selection.get()
        ports = sorted(list_ports.comports())
        self.port_picker.configure(values=[port.device for port in ports])
        if not self.port.get():
            preferred = next((port.device for port in ports if (port.vid, port.pid) == (0x1A86, 0x7523)), "")
            self.port.set(preferred or (ports[0].device if ports else "COM10"))
        try:
            apis = sd.query_hostapis()
            self.devices = {"Micro par défaut de Windows": None}
            for index, info in enumerate(sd.query_devices()):
                if info["max_input_channels"]:
                    api = apis[info["hostapi"]]["name"]
                    self.devices[f"{info['name']} · {api} [{index}]"] = index
            self.mic.configure(values=list(self.devices))
            self.selection.set(current if current in self.devices else next(iter(self.devices)))
            self.status.set("Micro arrêté")
        except sd.PortAudioError as error:
            self.status.set(str(error))

    def start(self):
        if self.worker is not None or self.selection.get() not in self.devices:
            return
        args = SimpleNamespace(device=self.devices[self.selection.get()], port=self.port.get().strip(),
                               preview=not self.matrix.get(), devices=False, test=False,
                               final_only=False, precise=self.mode.get() == "Précis",
                               max_speed=round(self.speed.get()))
        self.session = args
        self.stop.clear()
        self.live.set("")
        self.latest = ""
        self.status.set(f"Chargement du modèle {self.mode.get().lower()}…")
        self.set_active(True)
        self.worker = threading.Thread(target=self.listen, args=(args,), daemon=True)
        self.worker.start()

    def set_speed(self, value):
        speed = round(float(value))
        self.speed_label.set(f"{speed} px/s")
        if self.session is not None:
            self.session.max_speed = speed

    def listen(self, args):
        try:
            run(args, stop=self.stop,
                on_text=lambda phrase, final: self.events.put(("text", (phrase, final))),
                on_status=lambda status: self.events.put(("status", status)))
        except (OSError, RuntimeError, ValueError, sd.PortAudioError) as error:
            self.events.put(("done", str(error)))
        else:
            self.events.put(("done", "Micro arrêté"))

    def set_active(self, active):
        state = "disabled" if active else "normal"
        for control in (self.start_button, self.refresh_button, self.matrix_toggle, self.port_picker):
            control.configure(state=state)
        self.mic.configure(state="disabled" if active else "readonly")
        self.mode_picker.configure(state="disabled" if active else "readonly")
        self.stop_button.configure(state="normal" if active else "disabled")

    def request_stop(self):
        self.stop.set()
        self.stop_button.configure(state="disabled")
        self.status.set("Arrêt du micro…")

    def close(self):
        if self.worker is None:
            self.root.destroy()
        else:
            self.closing = True
            self.request_stop()

    def poll(self):
        while not self.events.empty():
            event, value = self.events.get_nowait()
            if event == "text":
                phrase, final = value
                if phrase:
                    if final:
                        self.history.configure(state="normal")
                        self.history.insert("end", phrase + "\n")
                        self.history.see("end")
                        self.history.configure(state="disabled")
                    if phrase != self.latest:
                        self.latest = phrase
                        self.live.set(" ".join(phrase.split()[-14:]))
            elif event == "status":
                if not self.stop.is_set():
                    self.status.set(value)
            elif event == "done":
                self.worker = None
                self.session = None
                if self.closing:
                    self.root.destroy()
                    return
                self.set_active(False)
                self.status.set(value)
        self.root.after(40, self.poll)


if __name__ == "__main__":
    root = tk.Tk()
    if sys.argv[1:] == ["--self-test"]:
        from sous_titres import MODEL
        from vosk import Model, KaldiRecognizer, SetLogLevel
        root.withdraw()
        window = SubtitlesWindow(root)
        SetLogLevel(-1)
        recognizer = KaldiRecognizer(Model(str(MODEL)), 16000)
        recognizer.AcceptWaveform(bytes(3200))
        root.destroy()
        raise SystemExit(0)
    SubtitlesWindow(root)
    root.mainloop()
