"""Teacher Eh Paano kung...si SIR: a pop-up guide who explains what just happened. Press Enter to continue."""
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QWidget

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
TEACHER_NAME = "Eh Paano kung...si SIR"


def load_portrait(filename, width=220, height=200):
    path = ASSETS_DIR / filename
    if not path.is_file():
        return None
    pixmap = QPixmap(str(path))
    if pixmap.isNull():
        return None
    scaled = pixmap.scaled(
        width, height,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = (scaled.width() - width) // 2
    y = (scaled.height() - height) // 2
    return scaled.copy(x, y, width, height)


LESSONS = {
    "intro": [
        f"Hi! I'm {TEACHER_NAME}. Tito ni Rene and Diwata Pares are two processes. They exchange information by sending messages.",
        "The 4 boxes in the middle are the BUFFER, also called the mailbox. It holds messages until Diwata Pares reads them.",
        "Each message is shown as a numbered envelope. The oldest stays on the left and leaves first.",
        "The 5 boxes below show synchronization: the steps that keep Tito ni Rene and Diwata Pares in order. Now press SEND!",
    ],
    "sent": [
        "That was SEND. Tito ni Rene checked for space, locked the mailbox, added the letter, then unlocked it.",
        "Last, signal(full) announced that a letter is ready. Look at the envelope in the buffer!",
    ],
    "received": [
        "That was RECEIVE. Diwata Pares checked for mail, locked the mailbox and took the OLDEST letter.",
        "After unlocking, signal(empty) announced that one slot is free again.",
    ],
    "sender_sleeps": [
        "The buffer is FULL: all 4 slots are used. So Tito ni Rene must wait, and the new letter is held safely.",
        "Without this waiting, an old message could be overwritten. Press RECEIVE to make space.",
    ],
    "sender_wakes": [
        "Diwata Pares freed a slot, so Tito ni Rene woke up and the waiting letter entered the buffer.",
        "This is synchronization: one process signals, and the waiting process continues.",
    ],
    "receiver_sleeps": [
        "The buffer is EMPTY. There is nothing to read, so Diwata Pares must wait.",
        "Press SEND. A new message will wake her up.",
    ],
    "receiver_wakes": [
        "Tito ni Rene's message woke Diwata Pares, and she received it right away.",
        "Remember: FULL means the sender waits. EMPTY means the receiver waits. The mutex lets only one in at a time.",
    ],
}


class Teacher(QWidget):
    def __init__(self, parent, on_close):
        super().__init__(parent)
        self.on_close = on_close
        self.pages, self.page, self.letters, self.tick = [], 0, 0, 0
        self.seen = set()
        self.portrait = load_portrait("teacher.jpg", 280, 280)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.hide()

    def teach(self, topics):
        """Explain each new topic once. Returns True if the teacher appeared."""
        new = [t for t in topics if t in LESSONS and t not in self.seen]
        if not new:
            return False
        self.seen.update(new)
        self.pages = [line for t in new for line in LESSONS[t]]
        self.page, self.letters = 0, 0
        self.place()
        self.show()
        self.raise_()
        self.timer.start(30)
        return True

    def place(self):
        parent = self.parentWidget()
        self.setGeometry(20, parent.height() - 250, parent.width() - 40, 230)

    def reset(self):
        self.seen.clear()
        self.timer.stop()
        self.hide()

    def animate(self):
        self.tick += 1
        self.letters += 2           # typewriter effect
        self.update()

    def advance(self):
        if not self.isVisible():
            return
        if self.letters < len(self.pages[self.page]):
            self.letters = len(self.pages[self.page])   # first Enter shows the whole text
        elif self.page + 1 < len(self.pages):
            self.page, self.letters = self.page + 1, 0
        else:
            self.timer.stop()
            self.hide()
            self.on_close()
        self.update()

    def mousePressEvent(self, _):
        self.advance()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(QPen(QColor("#ffd93d"), 4))
        p.setBrush(QColor("#fdfcff"))
        p.drawRoundedRect(QRectF(165, 10, w - 175, h - 20), 22, 22)

        def oval(x, y, rx, ry, color):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(x, y), rx, ry)

        if self.portrait:
            rect = QRectF(10, 40, 140, 140)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#0f0e2a"))
            p.drawRoundedRect(QRectF(4, 34, 152, 152), 28, 28)
            p.save()
            clip = QPainterPath()
            clip.addRoundedRect(rect, 24, 24)
            p.setClipPath(clip)
            p.drawPixmap(rect, self.portrait, QRectF(self.portrait.rect()))
            p.restore()
            p.setPen(QPen(QColor("#ffd93d"), 4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect, 24, 24)
        else:
            oval(80, 105, 74, 94, "#0f0e2a")            # backdrop
            oval(80, 38, 24, 22, "#2b1d3a")             # hair bun
            oval(80, 92, 56, 54, "#2b1d3a")             # hair
            oval(80, 205, 66, 56, "#0d9488")            # jacket
            oval(80, 102, 43, 46, "#e8b48c")            # face
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#1f2937"), 3))
            for x in (62, 98):
                p.drawEllipse(QPointF(x, 96), 14, 13)   # glasses
            p.drawLine(QPointF(76, 96), QPointF(84, 96))
            blink = self.tick % 90 < 4
            for x in (62, 98):
                oval(x, 96, 4, 1 if blink else 4, "#1f2937")
            talking = self.isVisible() and self.pages and self.letters < len(self.pages[self.page])
            oval(80, 125, 10, 3 + (self.tick // 3 % 3) * 3 if talking else 3, "#9f1239")

        def write(rect, text, size, color, flags):
            p.setPen(QColor(color))
            p.setFont(QFont("Segoe UI", size, QFont.Weight.Bold))
            p.drawText(rect, flags, text)

        if not self.pages:
            return
        left = Qt.AlignmentFlag.AlignLeft
        write(QRectF(190, 24, w - 220, 30), f"👨‍🏫 {TEACHER_NAME}", 14, "#0d9488", left)
        write(QRectF(190, 64, w - 220, 110), self.pages[self.page][:self.letters], 14,
              "#111827", left | Qt.TextFlag.TextWordWrap)
        write(QRectF(190, h - 48, w - 220, 26),
              f"{self.page + 1}/{len(self.pages)}    Press ENTER ⏎ to continue", 11,
              "#7c3aed", Qt.AlignmentFlag.AlignRight)
