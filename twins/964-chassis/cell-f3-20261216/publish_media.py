"""Add a caption outside each CPU capture, then encode a 12 fps design review."""
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

inputs, out, font = map(Path, sys.argv[1:])
shots = [
    ("cell", "CARRERA 2", "Central cell  /  shift tower in orange"),
    ("tunnel", "C2   OPEN", "Shift linkage and tower  /  service ducts in cyan"),
    ("driveline", "C4   OPEN", "Tube, shift guide and front drive reservations"),
    ("tools", "TOOL RELEASE", "Trial core, platen and side blocks  /  lid and roof removed"),
]


def caption(im, shot):
    label, title = shots[shot][1:]
    w, h = im.size
    k = w/1024
    card = Image.new("RGB", (w,h+2*round(31*k)), "#13232d")
    card.paste(im)
    draw = ImageDraw.Draw(card)
    def text(x, value, size, colour, anchor="lm"):
        draw.text((x*k, h+31*k), value, font=ImageFont.truetype(str(font), round(size*k)),
                  fill=colour, anchor=anchor)
    text(20, "F3    /    "+label, 16, "#73e0da")
    text(238, title, 16, "#ffffff")
    text(1004, "PACKAGING STUDY", 14, "#c4cfd6", "rm")
    return card


out.mkdir(parents=True,exist_ok=True)
for shot, (name, *_) in enumerate(shots):
    with Image.open(inputs / "stills" / (name + ".png")) as image:
        caption(image, shot).save(out / (name+".jpg"), quality=92, subsampling=0, optimize=True)
if (inputs / "frames/143.png").exists():
    frames = inputs / "titled"
    frames.mkdir(exist_ok=True)
    for i in range(144):
        with Image.open(inputs / "frames" / f"{i:03d}.png") as image:
            caption(image, sum(i >= start for start in (56,80,104))).save(frames/f"{i:03d}.png")
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","12","-i",str(frames/"%03d.png"),
                    "-frames:v","144","-c:v","libx264","-preset","slow","-crf","21",
                    "-pix_fmt","yuv420p","-movflags","+faststart",str(out/"review.mp4")],check=True)
