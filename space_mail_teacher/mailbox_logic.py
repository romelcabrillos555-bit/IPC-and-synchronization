"""Bounded-buffer mailbox logic (no GUI code here, so it is easy to explain and test)."""
from collections import deque

CAPACITY = 4


class Mailbox:
    def __init__(self, capacity=CAPACITY):
        self.capacity = capacity
        self.reset()

    def reset(self):
        self.queue = deque()
        self.waiting_message = None    # message held by a sleeping sender
        self.receiver_waiting = False  # True while the receiver sleeps
        self.next_id = 1

    # Counting semaphores, as seen by the processes
    @property
    def empty_slots(self):
        return self.capacity - len(self.queue)

    @property
    def full_slots(self):
        return len(self.queue)

    @property
    def sender_waiting(self):
        return self.waiting_message is not None

    def send(self):
        """Return a list of (event, message) pairs describing what happened."""
        if self.sender_waiting:
            return []                  # a sleeping process cannot act
        message = self.next_id
        self.next_id += 1
        if self.empty_slots == 0:
            self.waiting_message = message
            return [("sender_sleeps", message)]
        self.queue.append(message)
        events = [("sent", message)]
        if self.receiver_waiting:
            self.receiver_waiting = False
            events.append(("receiver_wakes", None))
            events.append(("received", self.queue.popleft()))
        return events

    def receive(self):
        if self.receiver_waiting:
            return []
        if not self.queue:
            self.receiver_waiting = True
            return [("receiver_sleeps", None)]
        events = [("received", self.queue.popleft())]
        if self.sender_waiting:
            message, self.waiting_message = self.waiting_message, None
            self.queue.append(message)
            events.append(("sender_wakes", None))
            events.append(("sent", message))
        return events
