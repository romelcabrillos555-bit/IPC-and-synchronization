"""Space Mail: a game about message passing, bounded buffers and synchronization."""
import math
import random
import sys

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (QColor, QFont, QKeySequence, QPainter, QPainterPath,
                         QPen, QShortcut)
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QVBoxLayout, QWidget)

from mailbox_logic import Mailbox
from sounds import Sounds
from teacher import Teacher, load_portrait

SENDER_NAME = "Tito ni Rene"
RECEIVER_NAME = "Diwata Pares"

# (title, what to do, event that completes it, lesson learned)
MISSIONS = [
    ("Send your first letter", "Press SEND.", "sent",
     "SEND puts a message into the mailbox. This is message passing."),
    ("Read the mail", "Press RECEIVE.", "received",
     "RECEIVE takes the oldest message first (FIFO queue)."),
    ("Fill it up", f"Keep pressing SEND until {SENDER_NAME} falls asleep.", "sender_sleeps",
     "Buffer FULL: the sender must wait, so no message gets lost."),
    (f"Wake {SENDER_NAME}", "Press RECEIVE to free a slot.", "sender_wakes",
     "The receiver SIGNALS that a slot is free, and the sender wakes up."),
    ("Empty the box", f"Keep pressing RECEIVE until {RECEIVER_NAME} falls asleep.", "receiver_sleeps",
     "Buffer EMPTY: the receiver must wait, because there is nothing to read."),
    (f"Wake {RECEIVER_NAME}", "Press SEND.", "receiver_wakes",
     "The sender SIGNALS that mail arrived, and the receiver wakes up."),
]

QUIZ = [
    ("The mailbox is FULL. What happens to the sender?",
     ["It waits", "It deletes old mail", "It crashes"], 0),
    ("The mailbox is EMPTY. What happens to the receiver?",
     ["It reads blank mail", "It waits", "It sends mail"], 1),
    ("Which message is received first?",
     ["The newest", "A random one", "The oldest"], 2),
    ("What does the mutex lock do?",
     ["Lets only one process touch the mailbox at a time",
      "Makes the mailbox bigger", "Speeds up messages"], 0),
]

# Flow shown under the scene, in the order the processes run it
SEND_FLOW = ["1. wait(empty)\nIs there space?", "2. lock(mutex)\nMy turn only",
             "3. add message\nDrop the letter", "4. unlock(mutex)\nDone",
             "5. signal(full)\nTell receiver"]
RECV_FLOW = ["1. wait(full)\nIs there mail?", "2. lock(mutex)\nMy turn only",
             "3. remove message\nTake the letter", "4. unlock(mutex)\nDone",
             "5. signal(empty)\nTell sender"]

YELLOW, PINK, GREEN, WHITE = "#ffd93d", "#ff6fb5", "#4ade80", "#ffffff"


class Scene(QWidget):
    """Draws the sender, mailbox, receiver, flying letters, stars and confetti."""

    def __init__(self, box):
        super().__init__()
        self.box = box
        self.shown = []          # letters currently drawn inside the mailbox
        self.flight = None       # [direction, message, progress 0..1]
        self.confetti = []
        self.tick = 0
        self.stars = [(random.random(), random.random()) for _ in range(60)]
        self.sender_pixmap = load_portrait("sender.jpg")
        self.receiver_pixmap = load_portrait("receiver.jpg")
        self.setMinimumSize(900, 300)

    def celebrate(self):
        colors = [YELLOW, PINK, GREEN, "#60a5fa"]
        self.confetti = [[random.uniform(0, self.width()), random.uniform(-200, 0),
                          random.uniform(-2, 2), random.uniform(3, 7),
                          random.choice(colors)] for _ in range(140)]

    def animate(self):
        self.tick += 1
        for c in self.confetti:
            c[0] += c[2]
            c[1] += c[3]
        self.confetti = [c for c in self.confetti if c[1] < self.height()]
        self.update()

    def text(self, p, rect, value, size, color=WHITE):
        p.setPen(QColor(color))
        p.setFont(QFont("Segoe UI", size, QFont.Weight.Bold))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, value)

    def robot(self, p, x, name, color, asleep, pixmap=None):
        y = 80 + (0 if asleep else math.sin(self.tick / 8 + x) * 5)
        rect = QRectF(x - 55, y, 110, 100)
        if pixmap:
            p.save()
            clip = QPainterPath()
            clip.addRoundedRect(rect, 24, 24)
            p.setClipPath(clip)
            p.drawPixmap(rect, pixmap, QRectF(pixmap.rect()))
            if asleep:
                p.fillRect(rect, QColor(15, 23, 42, 130))
            p.restore()
            p.setPen(QPen(QColor("#64748b" if asleep else color), 4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect, 24, 24)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#64748b" if asleep else color))
            p.drawRoundedRect(rect, 30, 30)
            p.setPen(QPen(QColor("#111827"), 5))
            for eye in (-22, 22):
                if asleep:
                    p.drawLine(QPointF(x + eye - 9, y + 40), QPointF(x + eye + 9, y + 40))
                else:
                    p.drawEllipse(QPointF(x + eye, y + 40), 5, 5)
            p.drawLine(QPointF(x - 15, y + 70), QPointF(x + 15, y + 70))
        if asleep:
            self.text(p, QRectF(x - 20, y - 55 - self.tick % 20, 100, 40), "Z z z", 18)
        self.text(p, QRectF(x - 100, 190, 200, 30), name, 12)
        self.text(p, QRectF(x - 100, 218, 200, 30),
                  "WAITING" if asleep else "READY", 11, PINK if asleep else GREEN)

    def letter(self, p, x, y, number):
        p.setPen(QPen(QColor("#92400e"), 2))
        p.setBrush(QColor(YELLOW))
        p.drawRoundedRect(QRectF(x - 30, y - 22, 60, 44), 6, 6)
        p.drawLine(QPointF(x - 28, y - 20), QPointF(x, y - 4))
        p.drawLine(QPointF(x + 28, y - 20), QPointF(x, y - 4))
        self.text(p, QRectF(x - 30, y - 4, 60, 26), f"#{number}", 11, "#111827")

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        p.fillRect(self.rect(), QColor("#17153b"))
        p.setPen(Qt.PenStyle.NoPen)
        for i, (sx, sy) in enumerate(self.stars):
            p.setBrush(QColor(255, 255, 255, 80 + int(70 * math.sin(self.tick / 10 + i))))
            p.drawEllipse(QPointF(sx * w, sy * self.height()), 2, 2)

        left, right, mid = 105, w - 105, w / 2
        self.robot(p, left, f"{SENDER_NAME} (Sender)", "#fb923c",
                   self.box.sender_waiting, self.sender_pixmap)
        self.robot(p, right, f"{RECEIVER_NAME}(Receiver)", "#a78bfa",
                   self.box.receiver_waiting, self.receiver_pixmap)

        count = len(self.shown)
        status = ("FULL" if count == self.box.capacity else
                  "EMPTY" if count == 0 else "HAS MAIL")
        self.text(p, QRectF(mid - 200, 35, 400, 35),
                  f"MAILBOX  {count}/{self.box.capacity}  {status}", 15,
                  PINK if status != "HAS MAIL" else GREEN)
        first = mid - (self.box.capacity - 1) * 40
        for i in range(self.box.capacity):
            x = first + i * 80
            p.setPen(QPen(QColor("#60a5fa"), 3, Qt.PenStyle.DashLine))
            p.setBrush(QColor("#25235c"))
            p.drawRoundedRect(QRectF(x - 37, 95, 74, 70), 12, 12)
            if i < count:
                self.letter(p, x, 130, self.shown[i])
        self.text(p, QRectF(mid - 200, 175, 400, 30), "next out  ←  oldest on the left", 10)
        if self.box.sender_waiting:
            self.letter(p, left + 100, 135, self.box.waiting_message)

        if self.flight:
            direction, number, t = self.flight
            start, end = (left, mid) if direction == "sent" else (mid, right)
            self.letter(p, start + (end - start) * t, 130 - math.sin(t * math.pi) * 100, number)

        p.setPen(Qt.PenStyle.NoPen)
        for x, y, _, _, color in self.confetti:
            p.setBrush(QColor(color))
            p.drawRect(QRectF(x, y, 8, 12))


class Game(QWidget):
    def __init__(self):
        super().__init__()
        self.box = Mailbox()
        self.sounds = Sounds()
        self.setWindowTitle("Space Mail: IPC and Synchronization Game")
        self.setStyleSheet("""
            QWidget { background:#0f0e2a; color:white; font-family:'Segoe UI'; font-size:14px; }
            QPushButton { background:#34327a; border-radius:12px; padding:10px; font-weight:bold; }
            QPushButton:hover { background:#4c49a8; }
            QPushButton:disabled { background:#25244a; color:#77759c; }
        """)
        layout = QVBoxLayout(self)

        self.mission = QLabel()
        self.mission.setWordWrap(True)
        self.mission.setStyleSheet("background:#25235c;border-radius:12px;padding:12px;font-size:17px;")
        layout.addWidget(self.mission)

        self.scene = Scene(self.box)
        layout.addWidget(self.scene, 1)

        flow = QHBoxLayout()
        self.steps = []
        for _ in range(5):
            label = QLabel()
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumHeight(58)
            flow.addWidget(label)
            self.steps.append(label)
        layout.addLayout(flow)

        self.explain = QLabel()
        self.explain.setWordWrap(True)
        self.explain.setMinimumHeight(60)
        layout.addWidget(self.explain)
        self.counters = QLabel()
        layout.addWidget(self.counters)

        buttons = QHBoxLayout()
        self.send_button = self.button("✉ SEND  (S)", "S", lambda: self.act(self.box.send), "#ea580c")
        self.recv_button = self.button("📬 RECEIVE  (R)", "R", lambda: self.act(self.box.receive), "#7c3aed")
        for b in (self.send_button, self.recv_button):
            b.setMinimumHeight(56)
            buttons.addWidget(b, 2)
        buttons.addWidget(self.button("↻ Restart", None, self.restart))
        self.sound_button = self.button("🔊 Sound on", None, self.toggle_sound)
        buttons.addWidget(self.sound_button)
        layout.addLayout(buttons)

        self.teacher = Teacher(self, self.after_lesson)
        for key in ("Return", "Enter"):
            QShortcut(QKeySequence(key), self, self.teacher.advance)

        self.events = []
        self.generation = 0      # lets Restart cancel delayed steps
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.frame)
        self.timer.start(30)
        self.restart()

    def button(self, title, key, action, color=None):
        b = QPushButton(title)
        if key:
            b.setShortcut(key)
        if color:
            b.setStyleSheet(f"QPushButton{{background:{color};font-size:18px;}}"
                            "QPushButton:disabled{background:#25244a;}")
        b.clicked.connect(action)
        return b

    def restart(self):
        self.generation += 1
        self.box.reset()
        self.events, self.level, self.score, self.busy = [], 0, 0, False
        self.scene.shown, self.scene.flight, self.scene.confetti = [], None, []
        self.show_flow(SEND_FLOW, -1)
        self.quiz_pending = False
        self.teacher.reset()
        self.teacher.teach(["intro"])
        self.explain.setText(f"{SENDER_NAME} sends letters. {RECEIVER_NAME} reads them. The mailbox holds only 4.")
        self.refresh()

    def toggle_sound(self):
        self.sounds.enabled = not self.sounds.enabled
        self.sound_button.setText("🔊 Sound on" if self.sounds.enabled else "🔇 Sound off")

    def refresh(self):
        if self.level < len(MISSIONS):
            title, task, _, _ = MISSIONS[self.level]
            self.mission.setText(f"<b>⭐ Mission {self.level + 1}/{len(MISSIONS)}: {title}</b>"
                                 f"<br>👉 {task} &nbsp;&nbsp; Score: {self.score}")
        else:
            self.mission.setText(f"<b>🏆 All missions done! Free play.</b> Score: {self.score}")
        self.counters.setText(f"Semaphores:  empty = {self.box.empty_slots} (free slots)   |   "
                              f"full = {self.box.full_slots} (letters waiting)")
        ready = not self.busy and not self.teacher.isVisible()
        self.send_button.setEnabled(ready and not self.box.sender_waiting)
        self.recv_button.setEnabled(ready and not self.box.receiver_waiting)

    def show_flow(self, names, active, color=GREEN):
        for i, label in enumerate(self.steps):
            label.setText(names[i])
            background = color if i == active else "#25235c"
            ink = "#111827" if i == active else WHITE
            label.setStyleSheet(f"background:{background};color:{ink};border-radius:10px;font-weight:bold;")

    def later(self, ms, action):
        generation = self.generation
        QTimer.singleShot(ms, lambda: generation == self.generation and action())

    def act(self, operation):
        if self.busy or self.teacher.isVisible():
            return
        self.events = operation()
        if self.events:
            self.busy = True
            self.done = [name for name, _ in self.events]
            self.refresh()
            self.next_event()

    def next_event(self):
        if not self.events:
            self.finish_action()
            return
        name, number = self.events.pop(0)
        if name == "sent":
            self.explain.setText(f"{SENDER_NAME} is sending letter #{number}...")
            self.run_flow(SEND_FLOW, 0, name, number)
        elif name == "received":
            self.explain.setText(f"{RECEIVER_NAME} is receiving letter #{number}...")
            self.run_flow(RECV_FLOW, 0, name, number)
        else:
            message, sound, flow, step, color = {
                "sender_sleeps": (f"🛑 Mailbox FULL! wait(empty) blocks {SENDER_NAME}. The letter is held safely.",
                                  "sleep", SEND_FLOW, 0, PINK),
                "receiver_sleeps": (f"🛑 Mailbox EMPTY! wait(full) blocks {RECEIVER_NAME} until mail arrives.",
                                    "sleep", RECV_FLOW, 0, PINK),
                "sender_wakes": (f"🔔 A slot is free! signal(empty) wakes {SENDER_NAME}.",
                                 "wake", SEND_FLOW, 0, YELLOW),
                "receiver_wakes": (f"🔔 Mail arrived! signal(full) wakes {RECEIVER_NAME}.",
                                   "wake", RECV_FLOW, 0, YELLOW),
            }[name]
            self.explain.setText(message)
            self.show_flow(flow, step, color)
            self.sounds.play(sound)
            self.refresh()
            self.later(1600, self.next_event)

    def run_flow(self, names, step, name, number):
        if step == 5:
            self.next_event()
            return
        self.show_flow(names, step)
        if step == 2:                      # the letter moves while the mutex is locked
            if name == "received":
                if number in self.scene.shown:
                    self.scene.shown.remove(number)
            self.scene.flight = [name, number, 0.0]
            self.sounds.play("send" if name == "sent" else "receive")
        self.later(800 if step == 2 else 380,
                   lambda: self.run_flow(names, step + 1, name, number))

    def frame(self):
        flight = self.scene.flight
        if flight:
            flight[2] += 0.045
            if flight[2] >= 1:
                if flight[0] == "sent":
                    self.scene.shown.append(flight[1])
                self.scene.flight = None
        self.scene.animate()

    def finish_action(self):
        self.busy = False
        self.scene.shown = list(self.box.queue)
        finished = False
        if self.level < len(MISSIONS) and MISSIONS[self.level][2] in self.done:
            self.explain.setText("✅ Mission complete! " + MISSIONS[self.level][3])
            self.level += 1
            self.score += 100
            self.sounds.play("win")
            self.scene.celebrate()
            finished = self.level == len(MISSIONS)
        if finished:
            self.quiz_pending = True
        # A wake-up lesson replaces the basic send/receive lesson for the same action
        wakes = [e for e in self.done if e.endswith("wakes")]
        self.teacher.teach(wakes or self.done)
        self.refresh()
        if not self.teacher.isVisible():
            self.after_lesson()

    def after_lesson(self):
        self.refresh()
        if self.quiz_pending:
            self.quiz_pending = False
            self.later(1200, self.quiz)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.teacher.isVisible():
            self.teacher.place()

    def quiz(self):
        for question, answers, correct in QUIZ:
            popup = QMessageBox(self)
            popup.setWindowTitle("Final Quiz")
            popup.setText(question)
            choices = [popup.addButton(a, QMessageBox.ButtonRole.ActionRole) for a in answers]
            popup.exec()
            right = popup.clickedButton() == choices[correct]
            self.score += 100 if right else 0
            self.sounds.play("win" if right else "wrong")
            QMessageBox.information(self, "Result", "✅ Correct!" if right
                                    else f"❌ The answer is: {answers[correct]}")
        self.scene.celebrate()
        self.refresh()
        total = 100 * (len(MISSIONS) + len(QUIZ))
        self.explain.setText(f"🎉 Final score: {self.score}/{total}. Synchronization keeps the "
                             "sender and receiver in step: wait when you must, signal when you finish.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    game = Game()
    game.resize(1000, 680)
    game.show()
    sys.exit(app.exec())
