"""Bir karenin yolculugu: geri cagrida her is kac ms surer?   (DeepStream 9, Python Service Maker)
Journey of one frame: how many ms does each job in the callback take?
Kullanim / usage:  python3 kare_yolculugu.py MOD [KAMERA]      (schoolstream_infer.txt ayni klasorde / in the same folder)
MOD: meta | copy | db | copy_jpg_db | olay_copy_jpg_db (30 karede bir / once in 30 frames)     jpg icin / needs: opencv-python-headless"""
import sys, time, ctypes as C, json, sqlite3, os
import numpy as np
from pyservicemaker import Pipeline, Probe, BufferOperator
DS="/opt/nvidia/deepstream/deepstream"; MODE=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 1
cuda=C.CDLL("libcuda.so.1"); ctx=C.c_void_p(); cuda.cuInit(0); cuda.cuDevicePrimaryCtxRetain(C.byref(ctx),0)
class DL(C.Structure):
    _fields_=[("data",C.c_void_p),("dt",C.c_int32),("did",C.c_int32),("ndim",C.c_int32),("code",C.c_uint8),("bits",C.c_uint8),("lanes",C.c_uint16),("shape",C.POINTER(C.c_int64)),("strides",C.POINTER(C.c_int64)),("off",C.c_uint64)]
G=C.pythonapi.PyCapsule_GetPointer; G.restype=C.c_void_p; G.argtypes=[C.py_object,C.c_char_p]
def to_ram(t):
    cap=t.__dlpack__(None); d=DL.from_address(G(cap,b"dltensor")); h,w,c=[d.shape[i] for i in range(3)]; pitch=d.strides[0] if d.strides else w*c
    b=np.empty((h,pitch),np.uint8); cuda.cuCtxPushCurrent(ctx)
    r=cuda.cuMemcpyDtoH_v2(b.ctypes.data_as(C.c_void_p),C.c_void_p(d.data+d.off),C.c_size_t(b.nbytes)); cuda.cuCtxPopCurrent(C.byref(C.c_void_p())); assert r==0,r
    return b[:,:w*c].reshape(h,w,c)
if "jpg" in MODE: import cv2
os.makedirs("cikti",exist_ok=True); db=f"cikti/{MODE}{N}.db"
if os.path.exists(db): os.remove(db)
class P(BufferOperator):
    def __init__(s): super().__init__(); s.t={k:[] for k in("meta","copy","jpg","db")}; s.k=0; s.at=[]; s.c=None; s.err=None
    def handle_buffer(s,buf):
        try:
            for fr in buf.batch_meta.frame_items:
                a=time.perf_counter(); rows=[(fr.pad_index,fr.frame_number,o.object_id,o.label,o.confidence,o.rect_params.left,o.rect_params.top,o.rect_params.width,o.rect_params.height) for o in fr.object_items]; b=time.perf_counter(); s.t["meta"].append(b-a); s.k+=1
                if "olay" in MODE and s.k%30: continue
                if "copy" in MODE:
                    img=to_ram(buf.extract(fr.batch_id)); c=time.perf_counter(); s.t["copy"].append(c-b); b=c
                if "jpg" in MODE:
                    cv2.imwrite(f"cikti/{s.k%20}.jpg",cv2.cvtColor(img,cv2.COLOR_RGB2BGR)); c=time.perf_counter(); s.t["jpg"].append(c-b); b=c
                if "db" in MODE:
                    if s.c is None: s.c=sqlite3.connect(db,check_same_thread=False); s.c.execute("create table d(a,b,c,d,e,f,g,h,i)")
                    s.c.executemany("insert into d values(?,?,?,?,?,?,?,?,?)",rows); s.c.commit(); s.t["db"].append(time.perf_counter()-b)
            s.at.append(time.perf_counter())
        except Exception as e: s.err=s.err or repr(e)
        return True
q=P(); p=Pipeline("x")
p.add("nvstreammux","mux",{"batch-size":N,"width":1920,"height":1080}).add("nvinfer","infer",{"config-file-path":"schoolstream_infer.txt","batch-size":N}).add("nvtracker","track",{"ll-lib-file":f"{DS}/lib/libnvds_nvmultiobjecttracker.so","ll-config-file":f"{DS}/samples/configs/deepstream-app/config_tracker_NvDCF_perf.yml"}).add("nvvideoconvert","conv").add("capsfilter","caps",{"caps":"video/x-raw(memory:NVMM), format=RGB"}).add("fakesink","sink",{"sync":0})
for i in range(N): p.add("nvurisrcbin",f"s{i}",{"uri":f"file://{DS}/samples/streams/sample_1080p_h264.mp4"}); p.link((f"s{i}","mux"),("","sink_%u"))
p.link("mux","infer","track","conv","caps","sink"); p.attach("caps",Probe("p",q)); p.start().wait()
f=lambda v:[round(1000*float(x),3) for x in (np.median(v),np.percentile(v,95))]
m=len(q.at)//10; print(json.dumps(dict(mod=MODE,kam=N,kare=q.k,fps=round((len(q.at)-1-m)*q.k/len(q.at)/(q.at[-1]-q.at[m])),ms={k:f(v[30:]) for k,v in q.t.items() if v},hata=q.err)))
