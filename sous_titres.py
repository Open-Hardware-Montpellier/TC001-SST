import argparse
import json
import sys
import time
import unicodedata
from contextlib import nullcontext
from pathlib import Path

import serial
import sounddevice as sd
from vosk import KaldiRecognizer, Model, SetLogLevel


MODEL = Path(__file__).with_name("vosk-model-small-fr-0.22")
EXTERNAL_MODELS = Path(sys.executable).parent if getattr(sys, "frozen", False) else MODEL.parent
PRECISE_MODEL = EXTERNAL_MODELS / "vosk-model-fr-0.22"


class StableWords:
    def __init__(self, final_only):
        self.final_only = final_only
        self.previous = []
        self.sent = 0

    def update(self, text, final):
        words = text.split()
        if final:
            new_words = words[self.sent:]
            self.previous = []
            self.sent = 0
            return new_words
        if self.final_only:
            return []

        stable_count = 0
        for before, now in zip(self.previous, words[:-1]):
            if before != now:
                break
            stable_count += 1
        self.previous = words
        new_words = words[self.sent:stable_count]
        self.sent = max(self.sent, stable_count)
        return new_words


def send_words(port, words, output=print):
    if not words:
        return
    phrase = " ".join(words)
    if output is not None:
        output(phrase, flush=True)
    if port is not None:
        pixels = phrase.upper().replace("Œ", "OE").replace("’", "'")
        pixels = unicodedata.normalize("NFKD", pixels).encode("ascii", "ignore")
        for start in range(0, len(pixels), 110):
            part = pixels[start:start + 110]
            separator = b" " if start == 0 else b""
            port.write(b"TXT " + separator + part + b"\n")


def handshake(port):
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        port.write(b"TC001?\n")
        if port.readline().strip() == b"TC001-SUBTITLES/1":
            return
    raise RuntimeError(f"{port.port} répond sans identification du firmware de sous-titres, ou ne répond pas.")


def run(args, stop=None, on_text=None, on_status=None):
    if args.devices:
        print(sd.query_devices())
        return
    connection = nullcontext(None)
    if not args.preview:
        connection = serial.Serial(baudrate=115200, timeout=0.25, write_timeout=0.5)
        connection.port = args.port
        connection.dtr = False
        connection.rts = False
    with connection as port:
        if port is not None:
            handshake(port)
            speed = args.max_speed
            port.write(f"SPD {speed}\n".encode("ascii"))
        if args.test:
            send_words(port, ["Bonjour", "la", "matrice", "!"])
            return

        SetLogLevel(-1)
        model_path = PRECISE_MODEL if args.precise else MODEL
        if not (model_path / "am" / "final.mdl").is_file():
            raise RuntimeError(f"Modèle français introuvable : {model_path.name}")
        model = Model(str(model_path))
        microphone = sd.query_devices(args.device, "input")
        rate = int(microphone["default_samplerate"])
        recognizer = KaldiRecognizer(model, rate)
        words = StableWords(args.final_only)
        frames = rate // 10
        with sd.RawInputStream(device=args.device, samplerate=rate, channels=1,
                               dtype="int16") as stream:
            if on_status:
                on_status(f"Écoute active · {microphone['name']}")
            else:
                print(f"Micro actif — {microphone['name']}. Ctrl+C pour arrêter.", flush=True)
            while stop is None or not stop.is_set():
                if port is not None and args.max_speed != speed:
                    speed = args.max_speed
                    port.write(f"SPD {speed}\n".encode("ascii"))
                pcm, overflow = stream.read(frames)
                if overflow:
                    print("Des échantillons micro ont été perdus.", file=sys.stderr)
                final = recognizer.AcceptWaveform(bytes(pcm))
                result = recognizer.Result() if final else recognizer.PartialResult()
                phrase = json.loads(result)["text" if final else "partial"]
                new_words = words.update(phrase, final)
                if on_text:
                    on_text(phrase, final)
                send_words(port, new_words, None if on_text else print)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sous-titres français sur Ulanzi TC001")
    parser.add_argument("--port", default="COM10")
    parser.add_argument("--device", type=int, help="Numéro de microphone donné par --devices")
    parser.add_argument("--devices", action="store_true", help="Lister les périphériques audio")
    parser.add_argument("--preview", action="store_true", help="Afficher uniquement dans la console")
    parser.add_argument("--final-only", action="store_true", help="Attendre la validation des phrases")
    parser.add_argument("--precise", action="store_true", help="Utiliser le modèle français complet")
    parser.add_argument("--max-speed", type=int, choices=range(20, 77), default=48,
                        metavar="20–76", help="Vitesse maximale de la matrice en pixels/seconde")
    parser.add_argument("--test", action="store_true", help="Envoyer un texte sans ouvrir le micro")
    try:
        run(parser.parse_args())
    except KeyboardInterrupt:
        print("\nMicro arrêté.")
    except (OSError, ValueError, RuntimeError, sd.PortAudioError) as error:
        sys.exit(str(error))
