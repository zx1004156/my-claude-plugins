"""從日文 EPUB 抽出章節與段落 → chapters.json
用法: python3 extract.py book.epub outdir [--gaiji '{"gaiji-003":"✿"}'] [--heading REGEX]
- 依 OPF spine 順序讀取 xhtml
- 移除 ruby 讀音（<rt>），保留原 ruby 清單供挑難字參考
- 外字圖片(gaiji)：alt 是單一字元就用 alt，否則用 --gaiji 對照表，再不行用 〓 並列出
- 章節判斷：<h1>~<h3>，或短段落符合 --heading（預設：「數字＋全形空白＋名稱」），
  都沒有的話每個 spine 檔案當一章
輸出 outdir/chapters.json、outdir/cover.jpg（若有）、outdir/meta.json
"""
import argparse, html, json, os, re, sys, zipfile, posixpath

ap = argparse.ArgumentParser()
ap.add_argument("epub"); ap.add_argument("outdir")
ap.add_argument("--gaiji", default="{}")
ap.add_argument("--heading", default=r"^([０-９0-9]{1,3}|第[一二三四五六七八九十百〇０-９0-9]+[章話部])[　 ](.{1,20})$")
a = ap.parse_args()
gmap = json.loads(a.gaiji); hre = re.compile(a.heading)
os.makedirs(a.outdir, exist_ok=True)
z = zipfile.ZipFile(a.epub)
cont = z.read("META-INF/container.xml").decode()
opf_path = re.search(r'full-path="([^"]+)"', cont).group(1)
opf = z.read(opf_path).decode("utf-8"); base = posixpath.dirname(opf_path)
items = {m.group(1): m.group(2) for m in re.finditer(r'<item\b[^>]*?\bid="([^"]+)"[^>]*?\bhref="([^"]+)"', opf)}
items.update({m.group(2): m.group(1) for m in re.finditer(r'<item\b[^>]*?\bhref="([^"]+)"[^>]*?\bid="([^"]+)"', opf)})
spine = re.findall(r'<itemref\b[^>]*?idref="([^"]+)"', opf)
title = html.unescape((re.search(r"<dc:title[^>]*>(.*?)</dc:title>", opf, re.S) or [None, ""])[1])
author = html.unescape((re.search(r"<dc:creator[^>]*>(.*?)</dc:creator>", opf, re.S) or [None, ""])[1])
# cover
cov = re.search(r'<item\b[^>]*properties="[^"]*cover-image[^"]*"[^>]*>', opf)
cover_href = re.search(r'href="([^"]+)"', cov.group(0)).group(1) if cov else None
if not cover_href:
    m = re.search(r'<meta name="cover" content="([^"]+)"', opf)
    cover_href = items.get(m.group(1)) if m else None
if cover_href:
    open(os.path.join(a.outdir, "cover.jpg"), "wb").write(z.read(posixpath.join(base, cover_href)))

unknown = {}
def gaiji(m):
    tag = m.group(0)
    if "gaiji" not in tag:  # 一般插圖直接略過
        return ""
    src = re.search(r'src="([^"]+)"', tag); alt = re.search(r'alt="([^"]*)"', tag)
    key = posixpath.splitext(posixpath.basename(src.group(1)))[0] if src else ""
    if key in gmap: return gmap[key]
    if alt and len(html.unescape(alt.group(1))) == 1: return html.unescape(alt.group(1))
    unknown[key] = alt.group(1) if alt else ""
    return "〓"

chs = []; files_used = 0
for idref in spine:
    href = items.get(idref)
    if not href or not href.endswith(("html", "htm")): continue
    t = z.read(posixpath.join(base, href)).decode("utf-8", "ignore")
    body = t.split("<body", 1)[-1]
    blocks = re.findall(r"<(h[1-6]|p)\b[^>]*>(.*?)</\1>", body, re.S)
    got = False
    for tag, inner in blocks:
        rb = []
        for r in re.findall(r"<ruby>(.*?)</ruby>", inner, re.S):
            rb.append((html.unescape(re.sub("<[^>]+>", "", re.sub(r"<rt>.*?</rt>", "", r, flags=re.S))),
                       "".join(re.findall(r"<rt>(.*?)</rt>", r, re.S))))
        s = re.sub(r"<img\b[^>]*>", gaiji, inner)
        s = re.sub(r"<rt>.*?</rt>|<rp>.*?</rp>", "", s, flags=re.S)
        s = html.unescape(re.sub("<[^>]+>", "", s)).strip("　 \n\t")
        if not s: continue
        m = hre.match(s)
        if tag in ("h1", "h2", "h3") or m:
            num, name = (m.group(1), m.group(2)) if m else ("", s)
            chs.append({"num": num, "name": name, "file": href, "paras": []}); got = True; continue
        if not chs:
            chs.append({"num": "", "name": "（前言）", "file": href, "paras": []})
        chs[-1]["paras"].append({"t": s, "ruby": rb})
chs = [c for c in chs if c["paras"]]
json.dump(chs, open(os.path.join(a.outdir, "chapters.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump({"title": title, "author": author, "cover": bool(cover_href)},
          open(os.path.join(a.outdir, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"title={title} author={author} cover={bool(cover_href)}")
for i, c in enumerate(chs):
    print(i, c["num"], c["name"], "paras", len(c["paras"]), "chars", sum(len(p["t"]) for p in c["paras"]))
if unknown: print("UNKNOWN GAIJI (用 --gaiji 指定):", unknown)
