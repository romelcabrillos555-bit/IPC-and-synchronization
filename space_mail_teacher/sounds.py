"""Creates small sound effects with Python only, so no audio files need downloading."""
import math
import os
import struct
import tempfile
import wave

from PyQt6.QtCore import QUrl

try:
    from PyQt6.QtMultimedia import QSoundEffect
except ImportError:
    QSoundEffect = None

RATE = 22050
TUNES = {
    "send": [(520, .07), (780, .09)],
    "receive": [(780, .07), (520, .09)],
    "sleep": [(300, .15), (220, .25)],
    "wake": [(440, .08), (660, .08), (880, .12)],
    "win": [(523, .12), (659, .12), (784, .12), (1047, .30)],
    "wrong": [(180, .25)],
}


def _write_wav(path, notes):
    frames = bytearray()
    for freq, seconds in notes:
        count = int(RATE * seconds)
        for i in range(count):
            fade = min(1.0, i / 200, (count - i) / 600)
            value = int(9000 * fade * math.sin(2 * math.pi * freq * i / RATE))
            frames += struct.pack("<h", value)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(bytes(frames))


class Sounds:
    def __init__(self):
        self.enabled = True
        self.effects = {}
        if QSoundEffect is None:
            return
        self.folder = tempfile.mkdtemp(prefix="spacemail_")
        for name, notes in TUNES.items():
            path = os.path.join(self.folder, name + ".wav")
            _write_wav(path, notes)
            effect = QSoundEffect()
            effect.setSource(QUrl.fromLocalFile(path))
            effect.setVolume(0.6)
            self.effects[name] = effect

    def play(self, name):
        if self.enabled and name in self.effects:
            self.effects[name].play()
