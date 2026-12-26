# Sky High Soles Instagram carousels, made in a Claude chat (Tav posts them to
# Instagram by hand; Dec 2026). Muse's layout (photo on top, text panel below)
# in the Elegant fonts and gold. See CLAUDE.md, "Instagram carousels".
#
#   python3 -I scripts/ig-carousel/build.py SPEC.json PHOTO_DIR OUT_DIR
#
# SPEC.json lists the slides (see two-pairs.json). Photos are read from PHOTO_DIR
# and are never committed. Writes OUT_DIR/<name>-1..N.png at 1080x1350, plus
# strip.png (all slides side by side, for checking at a glance).
import base64, glob, html, json, os, pathlib, re, struct, subprocess, sys

GOLD, BG, IVORY, W, H, PHOTO_H = "#C9A84C", "#0E0C0A", "#F3EDE4", 1080, 1350, 1000
GFONTS = "https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@1,600&family=Montserrat:wght@400;600&display=swap"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def curl(url, ua=None):
    cmd = ["curl", "-sS", "--fail", "--max-time", "30", url] + (["-A", ua] if ua else [])
    return subprocess.run(cmd, capture_output=True, check=True).stdout


def font_style():
    """Google Fonts (latin subset) embedded as base64, so headless Chromium renders them offline."""
    css = curl(GFONTS, UA).decode()
    faces = []
    for name, block in re.findall(r"/\* ([^*]+) \*/\s*(@font-face \{[^}]+\})", css):
        if name.strip() != "latin":
            continue
        url = re.search(r"url\((https://[^)]+)\)", block).group(1)
        faces.append(block.replace(url, "data:font/woff2;base64," + base64.b64encode(curl(url)).decode()))
    if len(faces) < 3:
        sys.exit(f"Expected 3 latin font faces from Google Fonts, got {len(faces)}")
    return "<style>" + "\n".join(faces) + "</style>"


def exif_orientation(tiff):
    end = "<" if tiff[:2] == b"II" else ">"
    ifd = struct.unpack(end + "I", tiff[4:8])[0]
    for k in range(struct.unpack(end + "H", tiff[ifd:ifd + 2])[0]):
        e = ifd + 2 + 12 * k
        if struct.unpack(end + "H", tiff[e:e + 2])[0] == 0x0112:
            return struct.unpack(end + "H", tiff[e + 8:e + 10])[0]
    return 1


def image_size(path):
    """(width, height) as the phone and Chromium show it (EXIF rotation applied).
    JPEG or PNG; no Pillow, which is broken in the cloud sandbox."""
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] != b"\xff\xd8":
        sys.exit(f"{path.name}: send it as a JPEG or PNG")
    i, turned = 2, False
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker == 0xFF or marker == 0x01 or 0xD0 <= marker <= 0xD8:
            i += 1 if marker == 0xFF else 2
            continue
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
            turned = exif_orientation(data[i + 10:i + 2 + length]) in (5, 6, 7, 8)
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return (h, w) if turned else (w, h)
        i += 2 + length
    sys.exit(f"{path.name}: couldn't read the photo's size")


def photo(path, crop):
    """Fill the W x PHOTO_H box from the photo. crop = [x0, y0, cw]: the top-left corner
    and the width of the cut, as fractions of the photo (as the phone shows it)."""
    x0, y0, cw = crop
    iw, ih = image_size(path)
    scale = W / (cw * iw)
    if x0 * iw + cw * iw > iw + 1:
        sys.exit(f"{path.name}: crop runs off the right edge")
    if y0 * ih + PHOTO_H / scale > ih + 1:
        sys.exit(f"{path.name}: crop runs off the bottom (lower y0 or narrow cw)")
    return (f'<div style="position:absolute;left:0;top:0;width:{W}px;height:{PHOTO_H}px;overflow:hidden;">'
            f'<img src="{path.resolve().as_uri()}" style="position:absolute;width:{iw*scale:.1f}px;height:{ih*scale:.1f}px;'
            f'left:{-x0*iw*scale:.1f}px;top:{-y0*ih*scale:.1f}px;"/>'
            f'<div style="position:absolute;left:0;right:0;bottom:0;height:200px;background:linear-gradient(to bottom,rgba(14,12,10,0),{BG});"></div></div>')


def chrome(n, total, handle, show_handle=True):
    # An end card whose instruction already names the account skips the small handle.
    small = "" if not show_handle else f'<div style="position:absolute;left:72px;bottom:56px;font-size:16px;font-weight:600;letter-spacing:1px;opacity:0.55;">{html.escape(handle)}</div>'
    return (small +
            f'<div style="position:absolute;right:72px;bottom:56px;font-size:16px;font-weight:600;letter-spacing:3px;color:{GOLD};">{n:02d} / {total:02d}</div>'
            f'<div style="position:absolute;left:0;right:0;bottom:0;height:4px;background:rgba(201,168,76,0.18);"></div>'
            f'<div style="position:absolute;left:0;bottom:0;height:4px;width:{W*n/total:.0f}px;background:{GOLD};"></div>')


def badge(series, size=15, pad="9px 18px"):
    return (f'<div style="position:absolute;top:56px;left:56px;padding:{pad};border:1.5px solid {GOLD};border-radius:999px;'
            f'color:{GOLD};font-size:{size}px;font-weight:600;letter-spacing:4px;background:rgba(14,12,10,0.6);">{html.escape(series)}</div>')


def label(t):
    return (f'<div style="font-size:16px;font-weight:600;letter-spacing:4px;color:{GOLD};">{html.escape(t)}</div>'
            f'<div style="width:56px;height:2px;background:{GOLD};margin:18px 0 22px;"></div>')


def serif(t, size, lh=1.18):
    return f'<div style="font-family:\'Cormorant Garamond\',serif;font-style:italic;font-weight:600;font-size:{size}px;line-height:{lh};">{html.escape(t)}</div>'


def page(fonts, body):
    return (f'<!doctype html><html><head><meta charset="utf-8">{fonts}</head><body style="margin:0;">'
            f'<div style="position:relative;width:{W}px;height:{H}px;background:{BG};overflow:hidden;font-family:Montserrat,sans-serif;color:{IVORY};">{body}</div></body></html>')


def build(spec, photos, fonts):
    series, handle, slides = spec["series"], spec.get("handle", "@sky_high_soles1"), spec["slides"]
    total, pages = len(slides), []
    for n, s in enumerate(slides, 1):
        if s.get("end"):
            # End card: one line, then one clear instruction (Tav: never a list of asks).
            body = (badge(series, 13, "7px 14px") +
                    f'<div style="position:absolute;left:96px;right:96px;top:470px;">{serif(s["headline"], 92, 1.05)}'
                    + (f'<div style="font-size:24px;margin-top:28px;opacity:0.8;">{html.escape(s["sub"])}</div>' if s.get("sub") else "")
                    + f'<div style="width:70px;height:2px;background:{GOLD};margin:64px 0 26px;"></div>'
                    f'<div style="font-size:24px;font-weight:600;letter-spacing:6px;color:{GOLD};white-space:pre-line;{"line-height:1.6;" if chr(10) in s["cta"] else ""}">{html.escape(s["cta"])}</div></div>')
        elif n == 1:
            # Cover: series badge, label, big headline and one plain line.
            body = (photo(photos / s["photo"], s["crop"]) + badge(series) +
                    f'<div style="position:absolute;left:72px;right:72px;top:1018px;">{label(s["label"])}{serif(s["headline"], 64, 1.1)}'
                    + (f'<div style="font-size:21px;margin-top:16px;opacity:0.85;">{html.escape(s["sub"])}</div>' if s.get("sub") else "")
                    + "</div>")
        else:
            body = (photo(photos / s["photo"], s["crop"]) +
                    f'<div style="position:absolute;left:72px;right:72px;top:1018px;">{label(s["label"])}{serif(s["text"], 40)}</div>')
        # The handle shows on every slide unless the end card's instruction already says it
        # (FOLLOW @SKY_HIGH_SOLES1); a "send this to..." end card keeps it.
        show = handle.lower() not in s.get("cta", "").lower()
        pages.append(page(fonts, body + chrome(n, total, handle, show)))
    return pages


def browser():
    found = [os.environ.get("CHROME", "")] + sorted(glob.glob("/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")) \
        + sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))
    for b in found:
        if b and os.access(b, os.X_OK):
            return b
    sys.exit("No headless Chromium found; set CHROME=/path/to/chrome")


def shoot(chrome_bin, html_file, png, width, height):
    subprocess.run([chrome_bin, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                    f"--window-size={width},{height}", "--virtual-time-budget=4000", f"--screenshot={png}", html_file.resolve().as_uri()],
                   capture_output=True, check=True)


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: build.py SPEC.json PHOTO_DIR OUT_DIR")
    spec_path, photos, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    spec = json.loads(spec_path.read_text())
    name = spec.get("name", spec_path.stem)
    out.mkdir(parents=True, exist_ok=True)
    pages = build(spec, photos, font_style())
    chrome_bin, pngs = browser(), []
    for i, p in enumerate(pages, 1):
        f = out / f"{name}-{i}.html"
        f.write_text(p)
        pngs.append(out / f"{name}-{i}.png")
        shoot(chrome_bin, f, pngs[-1], W, H)
    tiles = "".join(f'<img src="{p.resolve().as_uri()}" style="width:216px;height:270px;margin-right:6px;"/>' for p in pngs)
    strip = out / "strip.html"
    strip.write_text(f'<!doctype html><body style="margin:0;background:#222;padding:6px;display:flex;">{tiles}</body>')
    shoot(chrome_bin, strip, out / "strip.png", 12 + 222 * len(pngs), 282)
    print("\n".join(str(p) for p in pngs))
    if spec.get("caption"):
        print("\nCaption:\n" + spec["caption"])


if __name__ == "__main__":
    main()
