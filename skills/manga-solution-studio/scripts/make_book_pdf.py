# make_book_pdf.py
# 必要: pip install img2pdf pillow pikepdf
import io
import re
from pathlib import Path

import img2pdf
import pikepdf
from PIL import Image

INCLUDE_COVERS = False   # 表紙を先頭に入れたいときは True
R2L = True               # 右開き（日本の漫画）にする

BASE = Path(__file__).resolve().parent
cand = sorted(d for d in BASE.iterdir() if d.is_dir() and (list(d.glob("p01*.png")) or list(d.glob("p001*.png"))))
if not cand:
    raise SystemExit("p01*.png のあるフォルダが見つかりません。"
                     "スクリプトをフォルダと同じ場所に置いてください。")
if len(cand) > 1:
    print("候補が複数あります。先頭を使います:", [d.name for d in cand])
SRC = cand[0]
DST = BASE / "ハルトの脳内会議_完成版.pdf"


def sort_key(p: Path):
    n = p.name
    if n.startswith("表紙"):
        return (0, n)                    # 表紙（INCLUDE_COVERS時のみ先頭）
    if n.startswith("目次"):
        return (1, n)                    # 目次_1 → 目次_2
    m = re.match(r"p(\d+)", n)
    if m:
        return (2, int(m.group(1)), n)   # p00 → p00b → p00c → p01 …
    return (3, n)


def page_bytes(p: Path) -> bytes:
    with Image.open(p) as im:
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "PNG")
        return buf.getvalue()


files = sorted(SRC.glob("*.png"), key=sort_key)
if not INCLUDE_COVERS:
    files = [p for p in files if not p.name.startswith("表紙")]

print("フォルダ:", SRC)
print("ページ数:", len(files))
print("先頭:", [p.name for p in files[:4]])
print("末尾:", [p.name for p in files[-3:]])

a4 = (img2pdf.mm_to_pt(210), img2pdf.mm_to_pt(297))
pdf = img2pdf.convert([page_bytes(p) for p in files],
                      layout_fun=img2pdf.get_layout_fun(a4))

with pikepdf.open(io.BytesIO(pdf)) as doc:
    if R2L:
        doc.Root.ViewerPreferences = pikepdf.Dictionary(Direction=pikepdf.Name("/R2L"))
    doc.save(DST)

print("完成:", DST, f"({DST.stat().st_size/1024/1024:.1f} MB)")
