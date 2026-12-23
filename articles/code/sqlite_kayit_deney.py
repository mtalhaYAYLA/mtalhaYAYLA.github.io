"""Bir karenin tespitlerini SQLite'a yazmak kac ms surer?  Diskte calistirin, /tmp bellek olabilir.
How long does it take to write one frame's detections to SQLite?  Run it on a real disk; /tmp may be memory."""
import json, sqlite3, statistics, tempfile, time
from pathlib import Path
ROWS = [(0, 1, i, 'car', .9, 10., 20., 30., 40.) for i in range(18)]      # ornek videoda kare basina ~18 tespit

def run(folder, frames, every, wal):
    db = sqlite3.connect(Path(folder) / f'{every}{wal}.db')
    if wal: db.execute('pragma journal_mode=wal'); db.execute('pragma synchronous=normal')
    db.execute('create table d(cam,frame,id,label,conf,x,y,w,h)'); db.commit(); t = []
    for k in range(1, frames + 1):
        a = time.perf_counter(); db.executemany('insert into d values(?,?,?,?,?,?,?,?,?)', ROWS)
        if k % every == 0: db.commit()
        t.append((time.perf_counter() - a) * 1000)
    db.commit(); assert db.execute('select count(*) from d').fetchone()[0] == frames * len(ROWS); db.close()
    return dict(mean=round(statistics.mean(t), 3), median=round(statistics.median(t), 3), worst=round(max(t), 1))

if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir='.') as f:
        R = {n: run(f, 1500, e, w) for n, e, w in (('commit_each', 1, False), ('commit_30', 30, False), ('wal_each', 1, True))}
    print(json.dumps(R, indent=1)); Path('sqlite_kayit_sonuc.json').write_text(json.dumps(R))
