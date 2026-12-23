"""docker stop: PID 1 kim, sinyal kime gidiyor, kac kayit kayboluyor? Gercek konteynerlerle olcum."""
import subprocess, time, json, uuid, pathlib
from concurrent.futures import ThreadPoolExecutor
IMG = 'python:3.12-slim-bookworm'; D = lambda *a: subprocess.run(['docker', *a], capture_output=True, text=True)
APP = '''import signal, sys, time
stop = False
def on(*_):
    global stop; stop = True
if HANDLE: signal.signal(signal.SIGTERM, on)
f = open("/tmp/log.txt", "w"); n = 0        # tamponlu yazma: Python varsayilani
while not stop:
    n += 1; f.write(f"kayit {n}\\n"); open("/tmp/n", "w").write(str(n)); time.sleep(.01)
f.close()
'''
CASES = {'python, isleyici yok': (0, 0, 'exec'), 'python + isleyici': (1, 0, 'exec'), '--init, isleyici yok': (0, 1, 'exec'), 'betik, exec yok + isleyici': (1, 0, 'sh'), 'betik, exec var + isleyici': (1, 0, 'shexec')}
def run(job):
    name, i = job; h, init, mode = CASES[name]; app = APP.replace('HANDLE', str(bool(h))); c = 'yazi-sigterm-'+uuid.uuid4().hex[:8]
    cmd = {'exec': ['python', '-c', app], 'sh': ['sh', '-c', 'echo basladi; python -c "$0"; echo bitti', app], 'shexec': ['sh', '-c', 'echo basladi; exec python -c "$0"', app]}[mode]
    r = D('run', '-d', '--network', 'none', '--memory', '128m', '--name', c, *(['--init'] if init else []), IMG, *cmd); assert r.returncode == 0, r.stderr
    try:
        time.sleep(3); t = time.perf_counter(); D('stop', c); dt = time.perf_counter()-t; code = int(D('inspect', '-f', '{{.State.ExitCode}}', c).stdout)
        p = pathlib.Path('/tmp')/c; g = lambda f: (D('cp', f'{c}:/tmp/{f}', str(p)), p.read_text(), p.unlink())[1]
        made, disk = int(g('n') or 0), g('log.txt').count('\\n'.encode().decode('unicode_escape')); return name, dt, code, made, disk
    finally: D('rm', '-f', c)
if __name__ == '__main__':
    with ThreadPoolExecutor(5) as ex: R = list(ex.map(run, [(n, i) for i in range(3) for n in CASES]))
    out = {}
    for n in CASES:
        r = [x[1:] for x in R if x[0] == n]; out[n] = r; print(n, ' | '.join('%.2f sn kod %d uretilen %d diskte %d' % x for x in r))
    json.dump(out, open('sigterm_sonuc.json', 'w'))
