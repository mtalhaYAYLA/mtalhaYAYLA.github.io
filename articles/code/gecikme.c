/* nvinfer'e ayni anda tek batch verip her batch'in suresini olcer: ./gecikme "<pipeline>" cikti.csv sure_sn */
#include <gst/gst.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "gstnvdsmeta.h"
static GMutex m; static GCond c; static int busy; static gint64 t0, start; static long n; static FILE *f; static double sec;
static GstPadProbeReturn in(GstPad *p, GstPadProbeInfo *i, gpointer u){ g_mutex_lock(&m); while (busy) g_cond_wait(&c, &m); busy = 1; t0 = g_get_monotonic_time(); g_mutex_unlock(&m); return GST_PAD_PROBE_OK; }
static GstPadProbeReturn out(GstPad *p, GstPadProbeInfo *i, gpointer u){ gint64 t = g_get_monotonic_time(); NvDsBatchMeta *b = gst_buffer_get_nvds_batch_meta(GST_PAD_PROBE_INFO_BUFFER(i));
  g_mutex_lock(&m); if (++n == 200) start = t; if (n > 200) fprintf(f, "%.4f,%.4f,%d\n", (t-start)/1e6, (t-t0)/1e3, b ? b->num_frames_in_batch : 0); busy = 0; g_cond_signal(&c); g_mutex_unlock(&m);
  if (start && t-start > sec*1e6) { fclose(f); _exit(0); } return GST_PAD_PROBE_OK; }
int main(int a, char **v){ gst_init(&a, &v); GError *e = 0; GstElement *p = gst_parse_launch(v[1], &e); if (e) { printf("%s\n", e->message); return 1; } f = fopen(v[2], "w"); sec = atof(v[3]); GstElement *x = gst_bin_get_by_name(GST_BIN(p), "inf");
  gst_pad_add_probe(gst_element_get_static_pad(x, "sink"), GST_PAD_PROBE_TYPE_BUFFER, in, 0, 0); gst_pad_add_probe(gst_element_get_static_pad(x, "src"), GST_PAD_PROBE_TYPE_BUFFER, out, 0, 0); gst_element_set_state(p, GST_STATE_PLAYING); g_main_loop_run(g_main_loop_new(0, 0)); }
