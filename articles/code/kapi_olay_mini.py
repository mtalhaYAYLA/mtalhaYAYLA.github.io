"""Noktalardan olaya: calisma alani, 200 ms ornekleme, 30 sn pencere, 60 sn bekleme.
From points to events: sampling, a 30 s window and a 60 s cooldown.   python3 kapi_olay_mini.py"""
from collections import deque

class Door:
    def __init__(self, thr=30, need=4, hold=3, window=30, cooldown=60):
        self.thr, self.need, self.hold = thr, need, hold      # esik, kac nokta, kac ornek
        self.window, self.cooldown = window, cooldown
        self.state, self.run, self.opens, self.quiet = 'unknown', 0, deque(), {}

    def update(self, t, scores):                 # t: saniye / seconds, scores: her nokta icin puan
        seen = 'open' if sum(s > self.thr for s in scores) >= self.need else 'closed'
        self.run = self.run + 1 if seen != self.state else 0
        if self.run < self.hold: return None     # tek ornekle karar verme
        before, self.state, self.run = self.state, seen, 0
        if seen != 'open' or before == 'unknown': return None
        self.opens.append(t)
        while self.opens[0] < t - self.window: self.opens.popleft()
        n = len(self.opens)
        level = 'ERROR' if n >= 3 else 'WARNING' if n == 2 else None
        if level is None or t < self.quiet.get(level, 0): return None
        self.quiet[level] = t + self.cooldown
        return level

if __name__ == '__main__':
    door, opens = Door(), [(5, 7), (12, 14), (20, 22), (24, 26), (100, 102)]   # kapinin acik oldugu saniyeler
    for i in range(110 * 5):                     # saniyede 5 ornek
        t = i / 5
        is_open = any(a <= t < b for a, b in opens)
        glitch = 40 <= t < 40.4                  # iki ornek suren golge
        r = door.update(t, [80 if is_open or glitch else 5] * 6)
        if r: print(f'{t:6.1f} s  {r}  pencerede {len(door.opens)} acilma')
    print('son durum', door.state)
