"""Modeli degistirdikten sonra ayar dosyalari birbirini tutuyor mu?
Do the settings files still agree after you change the model?
Kullanim / usage:  python3 model_kontrol.py infer.txt siniflar.json KAMERA_SAYISI
siniflar.json: [{"id": 0, "code_name": "door"}, ...]     --dene / --test: ornek hatalarla kendini sinar"""
import configparser, json, re, sys, tempfile
from pathlib import Path

def check(infer, classes, cameras):
    c = configparser.ConfigParser(strict=False); c.read(infer); p = c['property']; base = Path(infer).parent; out = []
    path = lambda k: base / p[k]                      # mutlak yol verilirse aynen kalir
    if cameras < 1: out.append('kamera listesi bos / camera list is empty')
    lab = path('labelfile-path')
    if not lab.exists(): return out + [f'etiket dosyasi yok / label file missing: {lab.name}']
    labels = [x.strip() for x in lab.read_text().split('\n') if x.strip()]        # DeepStream de bos satiri atlar
    n = p.getint('num-detected-classes')
    if n != len(labels): out.append(f'num-detected-classes={n}, etiket / labels={len(labels)}')
    d = json.loads(Path(classes).read_text()); ids = [x['id'] for x in d]
    if sorted(ids) != list(range(len(ids))): out.append(f'sinif numaralari 0..{len(ids)-1} degil / ids not contiguous: {ids}')
    names = [x['code_name'] for x in sorted(d, key=lambda x: x['id'])]
    for i in range(max(len(names), len(labels))):
        a, b = (labels[i] if i < len(labels) else '-'), (names[i] if i < len(names) else '-')
        if a != b: out.append(f'sinif {i}: labels={a}, json={b}')
    batch = p.getint('batch-size'); eng = p.get('model-engine-file', '')
    if cameras > 0 and batch != cameras: out.append(f'batch-size={batch}, kamera / cameras={cameras}')
    m = re.search(r'_b(\d+)', eng)
    if m and int(m[1]) < batch: out.append(f'{Path(eng).name}: en cok / at most {m[1]}, batch-size={batch} -> her acilista yeniden derlenir / rebuilt at every start')
    if 'onnx-file' in p and not path('onnx-file').exists(): out.append(f'onnx yok / missing: {p["onnx-file"]}')
    return out

def demo():
    N = ['door', 'hinged', 'knob', 'lever']; J = [dict(id=i, code_name=n) for i, n in enumerate(N)]
    I = '[property]\nonnx-file=m.onnx\nmodel-engine-file=m.onnx_b2_gpu0_fp16.engine\nlabelfile-path=labels.txt\nnum-detected-classes=4\nbatch-size=2\n'
    cases = [('dogru / correct', I, '\n'.join(N), J, 2), ('sonda satir sonu yok ya da var / trailing newline', I, '\n'.join(N) + '\n\n', J, 2),
             ('etiket sirasi degisik / order changed', I, 'door\nknob\nhinged\nlever\n', J, 2), ('araya bos satir / blank line', I, 'door\n\nhinged\nknob\nlever\n', J, 2),
             ('eski sinif sayisi / old class count', I.replace('classes=4', 'classes=3'), '\n'.join(N), J, 2), ('kamera eklendi / camera added', I, '\n'.join(N), J, 4),
             ('kamera listesi bos / no cameras', I, '\n'.join(N), J, 0)]
    for name, infer, lab, js, cam in cases:
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t/'infer.txt').write_text(infer); (t/'labels.txt').write_text(lab); (t/'s.json').write_text(json.dumps(js)); (t/'m.onnx').touch()
            r = check(t/'infer.txt', t/'s.json', cam); print(f'{name}\n   ' + ('\n   '.join(r) or 'TAMAM / OK'))

if __name__ == '__main__':
    if len(sys.argv) != 4: demo()
    else:
        r = check(sys.argv[1], sys.argv[2], int(sys.argv[3])); print('\n'.join(r) or 'TAMAM / OK'); sys.exit(bool(r))
