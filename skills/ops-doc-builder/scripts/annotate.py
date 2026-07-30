#!/usr/bin/env python3
"""
Che du lieu ca nhan va danh so chu thich len anh chup man hinh that.

Ba nguyen tac ky thuat (rut ra tu loi thuc te khi lam ban demo):

1. KHONG dung ky tu emoji. Font he thong khong co glyph cho emoji nen se ve ra
   o vuong rong. Moi bieu tuong can thiet deu duoc ve bang hinh hoc.
2. Dang ky toan bo vung "khong duoc de len" TRUOC khi dat badge/nhan. Loi cu la
   dat nhan khi cac vung khac chua duoc dang ky, nen nhan de len nut.
3. Che du lieu ca nhan TRUOC khi ve chu thich, de khong bao gio co ban trung gian
   chua du lieu that kem chu thich.

Vi du:
  python3 annotate.py --in raw.png --out step1.png \
    --redact '[{"x1":470,"y1":300,"x2":560,"y2":330}]' \
    --mark '[{"x1":250,"y1":156,"x2":620,"y2":196,"n":1},
             {"x1":1046,"y1":287,"x2":1166,"y2":317,"n":2}]'

Toa do lay tu trinh duyet bang kha nang chay JavaScript trong trang cua agent (DevTools
console hoac tool tuong duong — xem agents/claude-code.md de biet ten tool cu the):
  [...document.querySelectorAll('SELECTOR')].map(e => {
    const r = e.getBoundingClientRect();
    return {x1: Math.round(r.left), y1: Math.round(r.top),
            x2: Math.round(r.right), y2: Math.round(r.bottom)};
  })
LUU Y: getBoundingClientRect tra toa do CSS pixel. Neu anh chup o mat do diem cao
(Retina, devicePixelRatio = 2) thi phai nhan toa do voi ty le do — dung --scale.
"""

import argparse
import json
import sys

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageStat
except ImportError:
    sys.exit("Thieu Pillow. Chay: pip3 install Pillow")

RED = "#D32F2F"
ORANGE = "#EF6C00"
WHITE = "#FFFFFF"

FONT_CANDIDATES = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size, bold=False):
    for path in FONT_CANDIDATES:
        try:
            if path.endswith(".ttc"):
                return ImageFont.truetype(path, size, index=1 if bold else 0)
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


class Annotator:
    BADGE_R = 17
    PAD = 7

    def __init__(self, path, scale=1.0):
        self.img = Image.open(path).convert("RGB")
        if scale != 1.0:
            pass  # toa do duoc nhan o ngoai, anh giu nguyen
        self.scale = scale
        self.d = ImageDraw.Draw(self.img)
        self.W, self.H = self.img.size
        self.busy = []

    # ---------- ha tang ----------
    def _box(self, b):
        s = self.scale
        return [int(b["x1"] * s), int(b["y1"] * s), int(b["x2"] * s), int(b["y2"] * s)]

    def occupy(self, r):
        self.busy.append((r[0], r[1], r[2], r[3]))

    def _hit(self, a, b):
        p = self.PAD
        return not (a[2] + p < b[0] or b[2] + p < a[0] or a[3] + p < b[1] or b[3] + p < a[1])

    def _in_bounds(self, r):
        return not (r[0] < 4 or r[1] < 4 or r[2] > self.W - 4 or r[3] > self.H - 4)

    def _free(self, r, ignore=()):
        if not self._in_bounds(r):
            return False
        return not any(self._hit(r, b) for b in self.busy if b not in ignore)

    def busyness(self, r):
        """Do 'do ron' cua mot vung bang do lech chuan pixel.

        Voi anh chup that, ta khong biet gi ve cac phan tu khac tren trang (khong co DOM),
        nen cach duy nhat de biet mot cho co trong hay khong la doc chinh pixel o do.
        Vung nen phang tra ve gia tri gan 0; vung co chu hoac duong ke tra ve gia tri cao.
        Day la cach sua loi nhan de len tieu de cot trong lan thu dau tien.
        """
        r = [max(0, int(r[0])), max(0, int(r[1])),
             min(self.W, int(r[2])), min(self.H, int(r[3]))]
        if r[2] <= r[0] or r[3] <= r[1]:
            return 999.0
        crop = self.img.crop(r).convert("L")
        return ImageStat.Stat(crop).stddev[0]

    BLANK_MAX = 6.0   # do lech chuan toi da de coi la nen trong

    def _pick_spot(self, cands, ignore=()):
        """Chon vi tri dat: uu tien cho vua khong trung vung da dang ky, vua la nen trong.
        Neu khong co cho nao ly tuong, tra ve cho it noi dung nhat kem canh bao."""
        scored = []
        for r in cands:
            if not self._free(r, ignore=ignore):
                continue
            b = self.busyness(r)
            if b <= self.BLANK_MAX:
                return r, True
            scored.append((b, r))
        if scored:
            scored.sort(key=lambda x: x[0])
            return scored[0][1], False
        return None, False

    # ---------- che du lieu ca nhan ----------
    def redact(self, boxes, style="blur"):
        """style: blur (lam nhoe, van thay bo cuc) hoac block (to kin mau xam)."""
        for item in boxes:
            r = self._box(item)
            if r[2] <= r[0] or r[3] <= r[1]:
                print("  canh bao: bo qua vung che khong hop le %s" % r, file=sys.stderr)
                continue
            if style == "block":
                self.d.rectangle(r, fill="#9AA5B5")
            else:
                region = self.img.crop(r).filter(ImageFilter.GaussianBlur(9))
                self.img.paste(region, (r[0], r[1]))
            self.d.rounded_rectangle(r, radius=3, outline=ORANGE, width=2)
            self.occupy(r)
        return len(boxes)

    # ---------- danh so ----------
    def mark(self, items):
        """items: [{x1,y1,x2,y2,n}]. Dang ky truoc toan bo box, sau do dat badge."""
        boxes = [(self._box(i), i["n"]) for i in items]
        for r, _ in boxes:
            self.occupy(r)

        placed = []
        for r, n in boxes:
            self.d.rounded_rectangle(r, radius=6, outline=RED, width=4)
            spot, clean = self._badge_spot(r)
            if spot is None:
                print("  canh bao: khong tim duoc cho nao cho so %s, dat sat goc tren-trai"
                      % n, file=sys.stderr)
                spot = [r[0] + 2, r[1] + 2, r[0] + 2 * self.BADGE_R, r[1] + 2 * self.BADGE_R]
            elif not clean:
                print("  luu y: so %s phai dat len vung co noi dung (khong con cho trong). "
                      "Mo anh xem lai xem co che mat chu quan trong khong." % n,
                      file=sys.stderr)
            self.d.ellipse(spot, fill=ORANGE, outline=WHITE, width=3)
            self.d.text(((spot[0] + spot[2]) / 2, (spot[1] + spot[3]) / 2), str(n),
                        font=load_font(18, True), fill=WHITE, anchor="mm")
            self.occupy(spot)
            placed.append(n)
        return placed

    def _badge_spot(self, box):
        x1, y1, x2, y2 = box
        R = self.BADGE_R
        centers = [(x1 - R, y1 - R), (x2 + R, y1 - R), (x1 - R, y2 + R), (x2 + R, y2 + R),
                   ((x1 + x2) // 2, y1 - R - 2), ((x1 + x2) // 2, y2 + R + 2),
                   (x1 - R - 2, (y1 + y2) // 2), (x2 + R + 2, (y1 + y2) // 2)]
        cands = [[bx - R, by - R, bx + R, by + R] for bx, by in centers]
        return self._pick_spot(cands, ignore=(tuple(box),))

    # ---------- nhan chu (dung han che) ----------
    def label(self, box, text):
        """Chi dung khi that can. Neu khong con cho trong, tra ve False thay vi ve de."""
        r = self._box(box)
        f = load_font(13, True)
        lw = self.d.textlength(text, font=f) + 26
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        gap = 44
        cands = [
            ("right", [r[2] + gap, cy - 16, r[2] + gap + lw, cy + 16]),
            ("below", [cx - lw / 2, r[3] + gap, cx + lw / 2, r[3] + gap + 32]),
            ("above", [cx - lw / 2, r[1] - gap - 32, cx + lw / 2, r[1] - gap]),
            ("left", [r[0] - gap - lw, cy - 16, r[0] - gap, cy + 16]),
        ]
        # Nhan chu chiem nhieu dien tich nen BAT BUOC phai dat vao nen trong that su.
        # Neu khong co cho trong, bo qua nhan thay vi ve de len noi dung.
        for side, lr in cands:
            if self._free(lr, ignore=(tuple(r),)) and self.busyness(lr) <= self.BLANK_MAX:
                self.d.rounded_rectangle(lr, radius=6, fill=RED)
                self.d.text(((lr[0] + lr[2]) / 2, (lr[1] + lr[3]) / 2), text,
                            font=f, fill=WHITE, anchor="mm")
                self._arrow(side, lr, r)
                self.occupy(lr)
                return True
        print("  BO QUA nhan %r: khong con vung nen trong nao quanh phan tu. Dung so thu tu "
              "va giai thich trong loi van duoi anh thay the (day la cach lam mac dinh)."
              % text, file=sys.stderr)
        return False

    def _arrow(self, side, lr, r):
        d = self.d
        if side in ("right", "left"):
            ay = (lr[1] + lr[3]) / 2
            if side == "right":
                d.line([lr[0] - 6, ay, r[2] + 10, ay], fill=RED, width=3)
                d.polygon([(r[2] + 6, ay), (r[2] + 18, ay - 7), (r[2] + 18, ay + 7)], fill=RED)
            else:
                d.line([lr[2] + 6, ay, r[0] - 10, ay], fill=RED, width=3)
                d.polygon([(r[0] - 6, ay), (r[0] - 18, ay - 7), (r[0] - 18, ay + 7)], fill=RED)
        else:
            ax = (lr[0] + lr[2]) / 2
            if side == "below":
                d.line([ax, lr[1] - 6, ax, r[3] + 10], fill=RED, width=3)
                d.polygon([(ax, r[3] + 6), (ax - 7, r[3] + 18), (ax + 7, r[3] + 18)], fill=RED)
            else:
                d.line([ax, lr[3] + 6, ax, r[1] - 10], fill=RED, width=3)
                d.polygon([(ax, r[1] - 6), (ax - 7, r[1] - 18), (ax + 7, r[1] - 18)], fill=RED)

    def save(self, path):
        self.img.save(path)


def main():
    p = argparse.ArgumentParser(description="Che du lieu ca nhan va danh so len anh chup man hinh")
    p.add_argument("--in", dest="src", required=True)
    p.add_argument("--out", dest="dst", required=True)
    p.add_argument("--redact", default="[]", help='JSON: [{"x1":..,"y1":..,"x2":..,"y2":..}]')
    p.add_argument("--redact-style", default="blur", choices=["blur", "block"])
    p.add_argument("--mark", default="[]", help='JSON: [{"x1":..,"y1":..,"x2":..,"y2":..,"n":1}]')
    p.add_argument("--label", default="[]",
                   help='JSON: [{"x1":..,..,"text":"..."}] — dung han che, uu tien danh so')
    p.add_argument("--scale", type=float, default=1.0,
                   help="Nhan toa do (dung 2.0 khi anh chup o man hinh Retina)")
    a = p.parse_args()

    ann = Annotator(a.src, scale=a.scale)
    n_red = ann.redact(json.loads(a.redact), style=a.redact_style)
    marks = json.loads(a.mark)
    placed = ann.mark(marks)
    n_lab = 0
    for item in json.loads(a.label):
        if ann.label(item, item["text"]):
            n_lab += 1
    ann.save(a.dst)

    print("Da luu %s  (che %d vung, danh so %s, nhan chu %d)"
          % (a.dst, n_red, placed or "khong co", n_lab))
    print("NHAC: bat buoc mo anh nay len xem lai bang tool Read, kiem 4 dieu — khong co o "
          "vuong loi font, so va nhan khong de len nhau, khong tran mep anh, du lieu ca nhan "
          "da che het.")


if __name__ == "__main__":
    main()
