"""Read manually selected photographs in a private directory. Publish no source images."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates
from scipy.signal import find_peaks

import fan_common as fc
from mount_screen import angular_gaps

# (digest, centre in the EXIF-corrected view). See MOUNT_EVIDENCE.md for links and scope.
HUBS = {
    "pe06": ("3ae3d02ce616f78be012ba6c36ecb83a1f93ac1a3f0d665643ee1c43ff7a8a29", (401, 317)),
    "pe14": ("3eea5bdcc068a4591f00c3515594261a87688e9599f519e87e3f06e8d9efd538", (294, 417)),
}


def count(image, centre, level):
    """Interpolate first radial crossing, normalize an ellipse, check spectral and peak counts."""
    theta = np.arange(720)*np.pi/360
    unit = np.stack([np.cos(theta), np.sin(theta)], axis=1)
    rays = np.linspace(22., 38., 161)
    points = centre + unit[:, None, :]*rays[None, :, None]
    grey = map_coordinates(image.astype(float), points[:, :, ::-1].transpose(2, 0, 1), order=1)
    ix = (grey > level).argmax(axis=1)
    if not ix.all():
        raise ValueError("missing bore edge or incorrect crop")
    i = np.arange(len(ix))
    a = grey[i, ix-1]
    radius = rays[ix-1] + .1*(level-a)/(grey[i, ix]-a)
    x, y = (unit*radius[:, None]).T
    fit = np.stack([x*x, 2*x*y, y*y, x, y], axis=1)
    xx, xy, yy, dx, dy = np.linalg.lstsq(fit, np.ones(len(ix)), rcond=None)[0]
    q = np.array([[xx, xy], [xy, yy]])
    shift = -.5*np.linalg.solve(q, [dx, dy])
    coords = (np.c_[x, y]-shift) @ np.linalg.cholesky(q)
    norm = np.linalg.norm(coords, axis=1)
    signal = np.interp(theta, np.arctan2(*coords[:, ::-1].T), 30*norm/norm.mean(), period=2*np.pi)
    signal = gaussian_filter1d(signal, 2, mode="wrap")
    peak = int(abs(np.fft.rfft(signal))[5:61].argmax()+5)
    indices = find_peaks(np.tile(signal, 3), distance=17, prominence=.6)[0]
    return dict(level=level, dominant_order=peak,
                peaks=int(((indices >= 720) & (indices < 1440)).sum()))


def rectify(outer8, inner4):
    """Use outer slot positions as a foreshortening reference, never a scale reference."""
    use = [i for i, xy in enumerate(outer8) if xy is not None]
    if len(use) < 5 or len(outer8) != 8 or np.shape(inner4) != (4, 2):
        raise ValueError("expected outer ring and four centres")
    theta = np.array(use)*np.pi/4
    fit = np.c_[np.cos(theta), np.sin(theta), np.ones(len(use))]
    measured = np.array([outer8[i] for i in use])
    matrix = np.linalg.lstsq(fit, measured, rcond=None)[0]
    xy = (inner4-np.mean(inner4, axis=0)) @ np.linalg.inv(matrix[:2])
    return dict(rms_px=float(np.sqrt(np.mean(np.sum((fit @ matrix-measured)**2, axis=1)))),
                gaps_deg=angular_gaps(xy).tolist(), relative_xy=xy.tolist())


def main():
    from PIL import Image, ImageOps
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = dict(scope="photo_hypotheses_only", code_sha256=fc.sha256(Path(__file__)),
                  scale_from_photos=None, hubs={}, patterns={})
    for name, (digest, centre) in HUBS.items():
        file = args.directory/(name+".jpg")
        if fc.sha256(file) != digest:
            raise ValueError("wrong photograph")
        with Image.open(file) as im:
            image = np.asarray(ImageOps.exif_transpose(im).convert("L"))
        result["hubs"][name] = [count(image, centre, t) for t in range(90, 141, 10)]
    path = args.directory/"landmarks.json"
    result["landmarks_sha256"] = fc.sha256(path)
    for name, photo in json.loads(path.read_text())["photos"].items():
        if name not in ("d01", "e03") or fc.sha256(args.directory/(name+".jpg")) != photo["sha256"]:
            raise ValueError("unidentified landmark source")
        for item, inner in photo["inner4"].items():
            result["patterns"][name+"_"+item] = rectify(photo["outer8"], inner)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
