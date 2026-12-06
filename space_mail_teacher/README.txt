SPACE MAIL - IPC and Synchronization Game

Run:
  pip install PyQt6
  python main.py

How to play: Eh Paano kung...si SIR explains things; press ENTER (or click his box) to continue.
Then follow the mission at the top. S = Send, R = Receive.
After 6 missions there is a 4-question quiz.

Where each requirement is:
  Mailbox communication ......... Tito ni Rene -> mailbox -> Diwata Pares
  Send and receive .............. SEND and RECEIVE buttons
  Messages shown in a queue ..... 4 numbered slots, oldest first
  Full / empty buffer ........... Missions 3-6 (a robot sleeps, then wakes)
  Synchronization explained ..... 5-step flow bar, semaphore counters, messages

Note: this is a visual simulation of the processes and semaphores;
it does not start real operating-system processes or threads.
