#!/usr/bin/env python3
"""
Kiem tra noi dung tai lieu van hanh truoc khi publish.

Kiem 4 thu, theo dung 4 quy tac van phong PO da chot:
  1. Emoji / ky tu bieu tuong  -> phai ve 0, vi Confluence noi bo khong publish duoc
  2. Tu tieng Anh con sot       -> canh bao, moi tu phai giai trinh duoc
  3. Ma he thong tran ra        -> canh bao (PENDING_APPROVAL, key=value, ma loi HTTP)
  4. Do day noi dung            -> canh bao neu qua ngan (dau hieu viet telegraphic)

Dung:
  python3 check_text.py duong/dan/toi/file.html
  python3 check_text.py duong/dan/toi/file.md
Ma tra ve: 0 neu khong co loi chan (emoji = 0), 1 neu con emoji.
"""

import re
import sys
import unicodedata

# --- Tu tieng Anh khong nen xuat hien trong noi dung cho operator ---
# Moi tu kem goi y thay the tieng Viet.
EN_REPLACE = {
    "prerequisite": "Cần chuẩn bị gì trước khi bắt đầu",
    "troubleshooting": "Xử lý khi gặp lỗi",
    "escalation": "Khi nào báo lên cấp trên và báo cho ai",
    "escalate": "báo lên cấp trên",
    "maker": "người tạo yêu cầu",
    "checker": "người duyệt",
    "known issue": "Các lỗi đã biết",
    "workaround": "cách xử lý tạm thời",
    "validation report": "Kết quả đối chiếu tài liệu yêu cầu với mô tả kỹ thuật",
    "settle": "tiền đã về ví (giải thích rõ thay vì dùng từ này)",
    "scope": "phạm vi áp dụng",
    "owner": "người phụ trách",
    "approver": "người phê duyệt",
    "dashboard": "trang theo dõi tình trạng hệ thống",
    "ticket": "phiếu hỗ trợ",
    "queue": "danh sách chờ",
    "sla": "thời gian phản hồi",
    "pii": "thông tin cá nhân của khách hàng",
    "audit trail": "những thông tin bắt buộc phải ghi lại",
    "faq": "Câu hỏi thường gặp",
    "rollback": "cách đảo ngược thao tác",
    "trigger": "Khi nào cần dùng tài liệu này",
    "last verified": "Lần cuối chạy thử thực tế",
    "next review": "Ngày cần xem lại",
    "document control": "Thông tin tài liệu",
    "four-eyes": "quy định hai người cùng xử lý",
    "status": "tình trạng",
    "config": "cấu hình hệ thống",
    "refund": "hoàn tiền",
    "pending": "chờ xử lý",
}

# Tu duoc phep vi thuong la chu tren UI, ten cong cu, hoac ten rieng cua to chuc — khong
# canh bao. Them ten thuong hieu/san pham cua to chuc ban vao day neu can (vi du ten cong
# ty, ten he thong noi bo) de tranh bi bao nham la "tieng Anh con sot".
ALLOWED = {"merchant", "ops portal", "confluence", "jira", "gitlab", "grafana",
           "submit", "uat", "enter", "ithelp", "slack"}

SYS_CODE_PATTERNS = [
    (r"\b[A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]+){1,}\b", "mã hệ thống dạng CHU_HOA_GACH_DUOI"),
    (r"\b[a-z][a-z0-9]*(?:\.[a-z0-9_]+){2,}\s*=", "khoá cấu hình dạng a.b.c="),
    (r"\bHTTP\s?[45]\d\d\b", "mã lỗi HTTP"),
    (r"\b(?:GET|POST|PUT|DELETE)\s+/", "đường dẫn API"),
]


def strip_markup(raw, is_html):
    if is_html:
        raw = re.sub(r"<style[^>]*>.*?</style>", " ", raw, flags=re.S | re.I)
        raw = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.S | re.I)
        raw = re.sub(r"<!--.*?-->", " ", raw, flags=re.S)
        raw = re.sub(r"<[^>]+>", " ", raw)
    else:
        raw = re.sub(r"```.*?```", " ", raw, flags=re.S)
        raw = re.sub(r"`[^`]*`", " ", raw)
    return re.sub(r"\s+", " ", raw)


def is_symbol(ch):
    cp = ord(ch)
    if 0x1F000 <= cp <= 0x1FAFF:            # emoji, pictograph
        return True
    if 0x2600 <= cp <= 0x27BF:              # misc symbols, dingbats
        return True
    if 0x2190 <= cp <= 0x21FF:              # mui ten
        return True
    if 0x25A0 <= cp <= 0x25FF:              # hinh khoi
        return True
    if cp in (0xFE0F, 0xFE0E, 0x20E3):      # variation selector, keycap
        return True
    if unicodedata.category(ch) == "So":     # Symbol, other
        return True
    return False


def main():
    if len(sys.argv) < 2:
        sys.exit("Dung: python3 check_text.py <file>")
    path = sys.argv[1]
    try:
        raw = open(path, encoding="utf-8").read()
    except FileNotFoundError:
        sys.exit("Khong tim thay file: %s" % path)
    except UnicodeDecodeError as e:
        sys.exit("File khong phai UTF-8 hop le (%s): %s" % (path, e))
    is_html = path.lower().endswith((".html", ".htm", ".xhtml"))
    text = strip_markup(raw, is_html)
    low = text.lower()

    print("=" * 72)
    print("KIEM TRA NOI DUNG: %s" % path)
    print("=" * 72)

    # 1. Emoji — loi chan
    hits = []
    for i, ch in enumerate(raw):
        if is_symbol(ch):
            ctx = raw[max(0, i - 45):i + 15].replace("\n", " ")
            hits.append((ord(ch), ch, ctx))
    print("\n[1] Emoji / ky tu bieu tuong: %d" % len(hits))
    if hits:
        print("    PHAI VE 0 — Confluence noi bo khong publish duoc trang co emoji,")
        print("    va font he thong khong co glyph nen anh se ra o vuong rong.")
        seen = set()
        for cp, ch, ctx in hits:
            if cp in seen:
                continue
            seen.add(cp)
            print("      U+%04X %r  ...%s..." % (cp, ch, ctx))
    else:
        print("    Dat.")

    # 2. Tieng Anh
    print("\n[2] Tu tieng Anh con trong noi dung:")
    found = []
    for w, vn in EN_REPLACE.items():
        if w in ALLOWED:
            continue
        n = len(re.findall(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", low))
        if n:
            found.append((w, n, vn))
    if found:
        found.sort(key=lambda x: -x[1])
        for w, n, vn in found:
            print("    %-20s %2d lan   -> nen dung: %s" % (w, n, vn))
        print("    Chi giu tieng Anh khi la chu tren UI hoac ma can doi chieu.")
    else:
        print("    Dat.")

    # 3. Ma he thong
    print("\n[3] Ma he thong tran ra ngoai:")
    any_code = False
    for pat, desc in SYS_CODE_PATTERNS:
        ms = re.findall(pat, text)
        ms = [m for m in ms if m.lower() not in ALLOWED and m not in ("VND", "PDF", "URL")]
        if ms:
            any_code = True
            uniq = sorted(set(ms))[:6]
            print("    %s: %s" % (desc, ", ".join(uniq)))
    if not any_code:
        print("    Dat.")
    else:
        print("    Ma he thong chi duoc giu khi operator that su phai doi chieu")
        print("    (vi du ten quyen de xin ITHELP). Con lai thay bang chu tren man hinh.")

    # 4. Do day
    words = len(text.split())
    print("\n[4] Do day noi dung: %d tu" % words)
    if words < 2500:
        print("    Canh bao: tai lieu van hanh day du thuong tu 3000 tu tro len.")
        print("    Kiem lai moi buoc co du 5 phan chua: dang o dau, viec can lam,")
        print("    sau khi lam, vi sao phai lam, neu khong dung thi xem muc nao.")
    else:
        print("    Dat.")

    print("\n" + "=" * 72)
    if hits:
        print("KET LUAN: CHUA DUOC PUBLISH — con %d ky tu emoji phai xoa." % len(hits))
        sys.exit(1)
    print("KET LUAN: khong con loi chan. Xem lai cac canh bao o tren truoc khi publish.")
    print("Dung quen bai kiem tra cuoi: doc lai toan bo voi cau hoi 'operator moi vao team")
    print("mot tuan, khong biet code, doc cau nay co phai di hoi ai khong?'")
    sys.exit(0)


if __name__ == "__main__":
    main()
