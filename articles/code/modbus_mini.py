"""Kucuk Modbus TCP istemcisi ve sahte PLC. Yalniz standart kutuphane.
A tiny Modbus TCP client and a fake PLC. Standard library only.
python3 modbus_mini.py"""
import json, socket, socketserver, struct, threading, time

# ---------- istemci / client ----------
class Modbus:
    def __init__(self, host, port=502, unit=1, timeout=1.0):
        self.s = socket.create_connection((host, port), timeout)
        self.unit, self.tid = unit, 0

    def _exact(self, n):
        buf = b''
        while len(buf) < n:
            part = self.s.recv(n - len(buf))
            if not part:
                raise ConnectionError('PLC closed the connection')
            buf += part
        return buf

    def _ask(self, pdu):
        self.tid = (self.tid + 1) & 0xFFFF
        self.s.sendall(struct.pack('>HHHB', self.tid, 0, len(pdu) + 1, self.unit) + pdu)
        tid, _, size, _ = struct.unpack('>HHHB', self._exact(7))
        body = self._exact(size - 1)
        if tid != self.tid:
            raise IOError('answer to another question')
        if body[0] & 0x80:
            raise IOError(f'PLC error code {body[1]}')
        return body

    def read(self, addr, count=1):                      # 0x03
        body = self._ask(struct.pack('>BHH', 3, addr, count))
        return struct.unpack(f'>{count}H', body[2:])

    def write(self, addr, *words):                      # 0x10
        self._ask(struct.pack('>BHHB', 16, addr, len(words), len(words) * 2)
                  + struct.pack(f'>{len(words)}H', *words))

    def coil(self, addr, on):                           # 0x05
        self._ask(struct.pack('>BHH', 5, addr, 0xFF00 if on else 0))

def to_int32(low, high):
    return struct.unpack('>i', struct.pack('>HH', high, low))[0]

def from_int32(value):
    high, low = struct.unpack('>HH', struct.pack('>i', value))
    return low, high

def bit(word, n):
    return bool(word >> n & 1)

# ---------- sahte PLC / fake PLC ----------
REG, COIL, LOCK = [0] * 100, [False] * 100, threading.Lock()

class Plc(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        while len(h := self.rfile.read(7)) == 7:
            tid, _, size, unit = struct.unpack('>HHHB', h)
            p = self.rfile.read(size - 1)
            fc, a, n = struct.unpack('>BHH', p[:5])
            with LOCK:
                if a + (n if fc in (3, 16) else 1) > 100: r = bytes([fc | 0x80, 2])
                elif fc == 3: r = struct.pack(f'>BB{n}H', 3, n * 2, *REG[a:a + n])
                elif fc == 16: REG[a:a + n] = struct.unpack(f'>{n}H', p[6:]); r = p[:5]
                elif fc == 5: COIL[a] = n == 0xFF00; r = p
                else: r = bytes([fc | 0x80, 1])
            self.wfile.write(struct.pack('>HHHB', tid, 0, len(r) + 1, unit) + r)

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True

if __name__ == '__main__':
    srv = Server(('127.0.0.1', 0), Plc)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    plc, out = Modbus(*srv.server_address), {}

    plc.write(10, *from_int32(-1500))
    low, high = plc.read(10, 2)
    out['32bit'] = dict(words=[low, high], signed=to_int32(low, high),
                        unsigned=high << 16 | low, swapped=to_int32(high, low))
    plc.coil(3, True)
    out['coil'] = COIL[3]
    try: plc.read(99, 2)
    except IOError as e: out['error'] = str(e)

    # Konum surekli degisirken iki yarimi ayri ayri okumak
    # Reading the two halves separately while the position keeps moving
    stop = threading.Event()
    def move():
        v = 60000
        while not stop.is_set():
            v = v + 7 if v < 71000 else 60000
            with LOCK: REG[20:22] = from_int32(v)
            time.sleep(0.0002)
    m = threading.Thread(target=move); m.start(); time.sleep(0.05)
    N, bad, sample = 200000, [0, 0], None
    for _ in range(N):
        v = to_int32(plc.read(20)[0], plc.read(21)[0])
        if not 60000 <= v <= 71006: bad[0] += 1; sample = sample or v
        if not 60000 <= to_int32(*plc.read(20, 2)) <= 71006: bad[1] += 1
    stop.set(); m.join()
    out['torn'] = dict(reads=N, two_requests=bad[0], one_request=bad[1], sample=sample)

    # 3 parca, her biri sensorun onunde 40 okuma / 3 parts, 40 polls each
    polls = ([0] * 25 + [1] * 40) * 3 + [0] * 25
    prev = level = edge = 0
    for w in polls:
        plc.write(30, w << 4)
        now = bit(plc.read(30)[0], 4)
        level += now; edge += now and not prev; prev = now
    out['sensor'] = dict(parts=3, level=level, edge=edge)
    print(json.dumps(out, indent=1))
