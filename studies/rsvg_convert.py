#!/usr/bin/env python3
"""Stand-in for rsvg-convert where only librsvg's library is installed.
usage: rsvg-convert [-z ZOOM] [-w W] [-h H] [-b COLOR] [-f png] [IN.svg] [-o OUT.png]   (stdin/stdout by default)"""
import ctypes as C, re, sys, tempfile, os
R = C.CDLL("librsvg-2.so.2"); K = C.CDLL("libcairo.so.2"); G = C.CDLL("libgobject-2.0.so.0")
class Rect(C.Structure):
    _fields_ = [(n, C.c_double) for n in ("x", "y", "width", "height")]
class GError(C.Structure):
    _fields_ = [("domain", C.c_uint32), ("code", C.c_int), ("message", C.c_char_p)]
for lib, name, res, args in (
    (R, "rsvg_handle_new_from_data", C.c_void_p, [C.c_char_p, C.c_size_t, C.c_void_p]),
    (R, "rsvg_handle_get_intrinsic_size_in_pixels", C.c_int, [C.c_void_p, C.c_void_p, C.c_void_p]),
    (R, "rsvg_handle_render_document", C.c_int, [C.c_void_p, C.c_void_p, C.POINTER(Rect), C.c_void_p]),
    (K, "cairo_image_surface_create", C.c_void_p, [C.c_int] * 3), (K, "cairo_create", C.c_void_p, [C.c_void_p]),
    (K, "cairo_set_source_rgb", None, [C.c_void_p] + [C.c_double] * 3), (K, "cairo_paint", None, [C.c_void_p]),
    (K, "cairo_surface_write_to_png", C.c_int, [C.c_void_p, C.c_char_p]), (K, "cairo_status", C.c_int, [C.c_void_p])):
    f = getattr(lib, name); f.restype = res; f.argtypes = args
o = {"z": 1.0, "w": None, "h": None, "b": None, "o": None, "f": "png"}; src = None; a = sys.argv[1:]
LONG = {"--zoom": "z", "--width": "w", "--height": "h", "--background-color": "b", "--output": "o", "--format": "f"}
while a:
    x = a.pop(0)
    if "=" in x and x.startswith("--"):
        x, v = x.split("=", 1); a.insert(0, v)
    k = LONG.get(x) or (x[1:] if re.fullmatch(r"-[zwhbof]", x) else None)
    if k: o[k] = a.pop(0)
    elif x.startswith("-") and x != "-": sys.exit(f"rsvg-convert stand-in: option {x} not supported")
    else: src = x
if o["f"] != "png": sys.exit("rsvg-convert stand-in: only png")
data = sys.stdin.buffer.read() if src in (None, "-") else open(src, "rb").read()
err = C.POINTER(GError)()
def fail(what): sys.exit(f"{what}: {err.contents.message.decode() if err else 'unknown error'}")
h = R.rsvg_handle_new_from_data(data, len(data), C.byref(err)) or fail("parse")
w, t = C.c_double(), C.c_double()
if not R.rsvg_handle_get_intrinsic_size_in_pixels(h, C.byref(w), C.byref(t)):
    m = re.search(rb'viewBox="([^"]+)"', data); w.value, t.value = [float(v) for v in re.split(rb"[ ,]+", m[1].strip())[2:]]
W, H = w.value * float(o["z"]), t.value * float(o["z"])
if o["w"] or o["h"]:
    s = min(float(o["w"]) / W if o["w"] else 1e9, float(o["h"]) / H if o["h"] else 1e9); W, H = W * s, H * s
W, H = max(1, round(W)), max(1, round(H))
surf = K.cairo_image_surface_create(0, W, H); cr = K.cairo_create(surf)
if o["b"]:
    c = o["b"].lstrip("#"); c = c if len(c) == 6 else {"white": "ffffff", "black": "000000"}[c]
    K.cairo_set_source_rgb(cr, *(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))); K.cairo_paint(cr)
if not R.rsvg_handle_render_document(h, cr, C.byref(Rect(0, 0, W, H)), C.byref(err)): fail("render")
if K.cairo_status(cr): sys.exit("cairo error")
out = o["o"]
if out and out != "-":
    if K.cairo_surface_write_to_png(surf, os.fsencode(out)): sys.exit(f"cannot write {out}")
else:
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "x.png"); K.cairo_surface_write_to_png(surf, os.fsencode(p)); sys.stdout.buffer.write(open(p, "rb").read())
