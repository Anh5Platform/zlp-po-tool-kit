#!/usr/bin/env python3
"""
Quet dinh ky So tay van hanh tren Confluence — bao 4 viec can lam.

  1. Trang qua ngay can xem lai            (doc nhan review-YYYY-MM-DD)
  2. PRD nguon da len phien ban moi        (so version hien tai voi manifest)
  3. Phieu loi da sua xong                 (tra Jira, de nghi xoa dong khoi trang loi da biet)
  4. Binh luan chua ai tra loi             (doc comment cua trang)

Script CHI BAO, KHONG TU SUA. Moi viec kem cau lenh can chay.

Ba trong bon viec la so sanh du lieu thuan, khong can AI — nen viet bang script cho
chac chan va khong ton gi. Chi khi phat hien co viec can sua moi goi tay den skill.

Can hai bien moi truong bat buoc: CONFLUENCE_BASE_URL va CONFLUENCE_BASIC_AUTH (hoac
CONFLUENCE_PAT). Hai bien tuy chon cho viec 3: JIRA_BASE_URL va JIRA_API_TOKEN — thieu thi
script bo qua viec tra Jira va van chay ba viec con lai.

Neu Confluence/Jira cua ban chi vao duoc qua mang noi bo/VPN, script nay PHAI chay tren mot
may co quyen truy cap do (khong chay tren cloud agent duoc). Xem references/scan-setup.md.

Dung:
  python3 scan_handbook.py                 # in bao cao ra man hinh
  python3 scan_handbook.py --json          # xuat JSON de xu ly tiep
  python3 scan_handbook.py --label khac    # doi nhan can quet
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime

DEFAULT_LABEL = "so-tay-van-hanh"
TIMEOUT = 30

# Trang thai Jira duoc coi la da sua xong
DONE_STATUSES = {"done", "closed", "resolved", "hoàn thành", "đã xong", "deployed", "released"}


# ----------------------------------------------------------------- auth
def load_env():
    """Doc cau hinh tu bien moi truong cua tien trinh.

    Khong doc bat ky shell rc file hay tep cau hinh ca nhan nao — nap bien moi truong theo
    cach cua he thong ban (export truc tiep, EnvironmentVariables cua launchd/systemd, hoac
    mot tep .env ban tu source truoc khi goi script nay).
    """
    env = {k: os.environ[k] for k in
           ("CONFLUENCE_BASE_URL", "CONFLUENCE_BASIC_AUTH", "CONFLUENCE_PAT",
            "JIRA_BASE_URL", "JIRA_API_TOKEN") if k in os.environ}
    missing = [k for k in ("CONFLUENCE_BASE_URL", "CONFLUENCE_BASIC_AUTH") if k not in env]
    if missing:
        sys.exit("Thieu bien moi truong: %s.\n"
                 "Xem muc 'Yeu cau moi truong' trong SKILL.md de biet cach nap."
                 % ", ".join(missing))
    return env


ENV = {}


def cf_get(path, params=None):
    url = ENV["CONFLUENCE_BASE_URL"].rstrip("/") + "/rest/api" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": "Basic " + ENV["CONFLUENCE_BASIC_AUTH"],
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8"))


def cf_download(link):
    """Tai attachment. Mot so Confluence Server/Data Center yeu cau PAT rieng cho endpoint
    download thay vi Basic auth — dung CONFLUENCE_PAT neu co, khong thi thu Basic."""
    url = link if link.startswith("http") else ENV["CONFLUENCE_BASE_URL"].rstrip("/") + link
    tok = ENV.get("CONFLUENCE_PAT")
    hdr = {"Authorization": ("Bearer " + tok) if tok else
                            ("Basic " + ENV["CONFLUENCE_BASIC_AUTH"])}
    req = urllib.request.Request(url, headers=hdr)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read().decode("utf-8")


def jira_search(keys):
    """Tra trang thai cac phieu loi. Bo qua neu chua cau hinh JIRA_BASE_URL/JIRA_API_TOKEN."""
    if not keys:
        return {}
    base = ENV.get("JIRA_BASE_URL")
    token = ENV.get("JIRA_API_TOKEN")
    if not base or not token:
        print("  (chua cau hinh JIRA_BASE_URL/JIRA_API_TOKEN — bo qua viec 3)", file=sys.stderr)
        return {}
    jql = "key in (%s)" % ",".join(keys)
    url = ("%s/rest/api/2/search?jql=%s&fields=status,summary&maxResults=100"
           % (base.rstrip("/"), urllib.parse.quote(jql)))
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print("  (khong tra duoc Jira: %s — bo qua viec 3)" % e, file=sys.stderr)
        return {}
    result = {}
    for issue in data.get("issues", []):
        result[issue["key"]] = {
            "status": issue["fields"]["status"]["name"],
            "summary": issue["fields"].get("summary", ""),
        }
    return result


# ----------------------------------------------------------------- 4 viec quet
def find_pages(label):
    cql = 'label="%s" and type=page' % label
    data = cf_get("/content/search", {
        "cql": cql, "limit": 100,
        "expand": "version,metadata.labels,ancestors",
    })
    return data.get("results", [])


def review_date_of(page):
    for lb in page.get("metadata", {}).get("labels", {}).get("results", []):
        m = re.fullmatch(r"review-(\d{4})-(\d{2})-(\d{2})", lb.get("name", ""))
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def read_manifest(page_id):
    try:
        att = cf_get("/content/%s/child/attachment" % page_id, {"filename": "manifest.json"})
        results = att.get("results", [])
        if not results:
            return None
        link = results[0]["_links"]["download"]
        return json.loads(cf_download(link))
    except Exception:
        return None


def unanswered_comments(page_id, owner_hint=None):
    """Tra ve cac binh luan moi hon lan tra loi cuoi cua nguoi phu trach."""
    try:
        data = cf_get("/content/%s/child/comment" % page_id,
                      {"expand": "version,history", "limit": 50})
    except Exception:
        return []
    items = []
    for c in data.get("results", []):
        ver = c.get("version", {})
        by = (ver.get("by") or {}).get("displayName", "")
        when = ver.get("when", "")[:10]
        items.append({"by": by, "when": when})
    if not items:
        return []
    items.sort(key=lambda x: x["when"])
    if owner_hint:
        last_owner = None
        for i, it in enumerate(items):
            if owner_hint.lower() in it["by"].lower():
                last_owner = i
        if last_owner is not None:
            return items[last_owner + 1:]
    # khong biet nguoi phu trach: bao binh luan trong 60 ngay gan nhat de user tu xem
    today = date.today()
    recent = []
    for it in items:
        try:
            d = datetime.strptime(it["when"], "%Y-%m-%d").date()
        except ValueError:
            continue
        if (today - d).days <= 60:
            recent.append(it)
    return recent


# ----------------------------------------------------------------- main
def scan(label):
    today = date.today()
    pages = find_pages(label)
    report = {"scanned_at": today.isoformat(), "label": label,
              "page_count": len(pages), "items": []}

    all_issues = {}
    per_page_issues = {}
    for p in pages:
        mf = read_manifest(p["id"])
        if mf:
            keys = mf.get("tracked_issues", []) or []
            per_page_issues[p["id"]] = keys
            for k in keys:
                all_issues[k] = None
    jira = jira_search(sorted(all_issues.keys()))

    for p in pages:
        pid, title = p["id"], p["title"]
        url = ENV["CONFLUENCE_BASE_URL"].rstrip("/") + "/pages/viewpage.action?pageId=" + pid
        entry = {"page_id": pid, "title": title, "url": url, "todos": []}

        # viec 1 — qua ngay xem lai
        rd = review_date_of(p)
        if rd is None:
            entry["todos"].append({
                "kind": "thieu_nhan_review",
                "msg": "Trang chua co nhan review-YYYY-MM-DD nen khong theo doi duoc "
                       "ngay xem lai. Can gan nhan.",
                "cmd": None,
            })
        elif rd <= today:
            entry["todos"].append({
                "kind": "qua_ngay_xem_lai",
                "msg": "Da qua ngay can xem lai %s (%d ngay)." % (rd, (today - rd).days),
                "cmd": "/ops-doc-builder verify %s" % url,
            })

        # viec 2 — PRD len version moi
        mf = read_manifest(pid)
        if mf is None:
            entry["todos"].append({
                "kind": "thieu_manifest",
                "msg": "Trang khong co manifest.json nen khong so duoc phien ban PRD "
                       "va khong cap nhat tung phan duoc.",
                "cmd": None,
            })
        else:
            prd = (mf.get("sources") or {}).get("prd") or {}
            if prd.get("page_id"):
                try:
                    cur = cf_get("/content/%s" % prd["page_id"], {"expand": "version"})
                    cur_v = cur.get("version", {}).get("number")
                    old_v = prd.get("version")
                    if cur_v and old_v and cur_v > old_v:
                        entry["todos"].append({
                            "kind": "prd_doi",
                            "msg": "PRD nguon da len phien ban %s (tai lieu sinh tu phien ban "
                                   "%s). Can xem diff xem co phai sua noi dung khong — "
                                   "version tang co the chi la sua loi chinh ta."
                                   % (cur_v, old_v),
                            "cmd": "/ops-doc-builder update %s" % url,
                        })
                except Exception as e:
                    entry["todos"].append({
                        "kind": "khong_doc_duoc_prd",
                        "msg": "Khong doc duoc trang PRD nguon (%s)." % e, "cmd": None,
                    })

            # viec 3 — phieu loi da sua xong
            done = []
            for k in per_page_issues.get(pid, []):
                info = jira.get(k)
                if info and info["status"].strip().lower() in DONE_STATUSES:
                    done.append("%s (%s)" % (k, info["status"]))
            if done:
                entry["todos"].append({
                    "kind": "phieu_loi_da_sua",
                    "msg": "Cac phieu loi da xong: %s. Can xoa dong tuong ung khoi trang "
                           "Cac loi da biet — cach xu ly tam thoi het han con nguy hiem hon "
                           "khong co." % ", ".join(done),
                    "cmd": None,
                })

        # viec 4 — binh luan chua tra loi
        owner = None
        if mf:
            owner = (mf.get("owner") or {}).get("name") if isinstance(mf.get("owner"), dict) \
                else mf.get("owner")
        cmts = unanswered_comments(pid, owner)
        if cmts:
            who = ", ".join(sorted({c["by"] for c in cmts if c["by"]}))
            entry["todos"].append({
                "kind": "binh_luan_chua_tra_loi",
                "msg": "Co %d binh luan chua thay nguoi phu trach tra loi (tu: %s). "
                       "Binh luan cua operator la tin hieu som nhat cho biet tai lieu "
                       "khac thuc te." % (len(cmts), who or "khong ro"),
                "cmd": None,
            })

        if entry["todos"]:
            report["items"].append(entry)

    return report


def print_report(rep):
    print("=" * 74)
    print("QUET SO TAY VAN HANH — %s" % rep["scanned_at"])
    print("Quet %d trang co nhan '%s'" % (rep["page_count"], rep["label"]))
    print("=" * 74)
    if rep["page_count"] == 0:
        print("\nKhong tim thay trang nao co nhan '%s'." % rep["label"])
        print("Kiem tra lai: cac trang so tay da duoc gan nhan nay chua?")
        return
    if not rep["items"]:
        print("\nKhong co viec gi can lam. Toan bo so tay con trong han.")
        return
    print("\nCo %d trang can xu ly:\n" % len(rep["items"]))
    for it in rep["items"]:
        print("-" * 74)
        print(it["title"])
        print(it["url"])
        for t in it["todos"]:
            print("   * [%s] %s" % (t["kind"], t["msg"]))
            if t.get("cmd"):
                print("     Chay: %s" % t["cmd"])
        print()
    print("=" * 74)
    print("Script chi bao, khong tu sua. Xem diff truoc khi quyet dinh sua.")


def main():
    global ENV
    ap = argparse.ArgumentParser(description="Quet dinh ky So tay van hanh")
    ap.add_argument("--label", default=DEFAULT_LABEL)
    ap.add_argument("--json", action="store_true", help="Xuat JSON thay vi van ban")
    a = ap.parse_args()

    ENV = load_env()
    try:
        rep = scan(a.label)
    except urllib.error.HTTPError as e:
        sys.exit("Loi HTTP %s tu Confluence. Neu 401/403 thi token het han — cap nhat "
                 "CONFLUENCE_BASIC_AUTH/CONFLUENCE_PAT." % e.code)
    except urllib.error.URLError as e:
        sys.exit("Khong ket noi duoc %s (%s).\nNeu Confluence chi vao duoc qua mang noi "
                 "bo/VPN, kiem tra da bat mang can thiet chua."
                 % (ENV.get("CONFLUENCE_BASE_URL", "?"), e.reason))

    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print_report(rep)
    sys.exit(0 if not rep["items"] else 2)


if __name__ == "__main__":
    main()
