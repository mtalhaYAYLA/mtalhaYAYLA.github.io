"""SchoolStream, ders 4: tespit say, nesne say, olay say.
SchoolStream, lesson 4: count detections, objects and events.   (DeepStream 9, Python Service Maker)
Calistirma / run:  python3 schoolstream_ders4.py [video.mp4] [infer.txt]"""
import sys
from pyservicemaker import Pipeline, Probe, BatchMetadataOperator

DS = "/opt/nvidia/deepstream/deepstream"
VIDEO = sys.argv[1] if len(sys.argv) > 1 else f"{DS}/samples/streams/sample_1080p_h264.mp4"
CONFIG = sys.argv[2] if len(sys.argv) > 2 else "schoolstream_infer.txt"
TRACKER = f"{DS}/samples/configs/deepstream-app/config_tracker_NvDCF_perf.yml"
LINE_Y = 540                        # ekranin ortasindaki yatay cizgi / horizontal line

class Counter(BatchMetadataOperator):
    def __init__(self):
        super().__init__()
        self.frames = self.detections = 0
        self.last_y, self.events = {}, []

    def handle_metadata(self, batch):          # her grup icin cagrilir / called for every batch
        for frame in batch.frame_items:
            self.frames += 1
            for obj in frame.object_items:
                self.detections += 1
                foot = obj.rect_params.top + obj.rect_params.height
                key = (frame.pad_index, obj.object_id)
                before = self.last_y.get(key)
                self.last_y[key] = foot
                if before is not None and before < LINE_Y <= foot:
                    self.events.append((frame.frame_number, obj.object_id, obj.label))

counter = Counter()
p = Pipeline("schoolstream")
p.add("nvurisrcbin", "src", {"uri": f"file://{VIDEO}"})
p.add("nvstreammux", "mux", {"batch-size": 1, "width": 1920, "height": 1080})
p.add("nvinfer", "infer", {"config-file-path": CONFIG})
p.add("nvtracker", "track", {"ll-lib-file": f"{DS}/lib/libnvds_nvmultiobjecttracker.so", "ll-config-file": TRACKER})
p.add("fakesink", "sink", {"sync": 0})
p.link(("src", "mux"), ("", "sink_%u")).link("mux", "infer", "track", "sink")
p.attach("track", Probe("counter", counter))
p.start().wait()

print(f"kare/frames       {counter.frames}")
print(f"tespit/detections {counter.detections}")
print(f"nesne/objects     {len(counter.last_y)}")
print(f"olay/events       {len(counter.events)}")
print("ilk/first", counter.events[:3])
