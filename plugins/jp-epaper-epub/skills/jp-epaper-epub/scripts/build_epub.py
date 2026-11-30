"""產生日中對照 EPUB
用法: python3 build_epub.py workdir out.epub 0:ch01_a.tsv,ch01_b.tsv [1:ch02.tsv ...]
workdir 內要有 extract.py 產出的 chapters.json、meta.json、（可選）cover.jpg
版面：每段 = 日文（明朝）→ 中文（左側粗線）→ 難字（細虛線上方分隔，「漢字（よみ）意思」）
"""
import json, os, sys, zipfile, uuid, html, datetime
E = html.escape
wd, out, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
chs = json.load(open(os.path.join(wd, "chapters.json"), encoding="utf-8"))
meta = json.load(open(os.path.join(wd, "meta.json"), encoding="utf-8"))
cover_path = os.path.join(wd, "cover.jpg"); has_cover = os.path.exists(cover_path)
css = """body{margin:0 0.3em;line-height:1.7;}
h1{font-size:1.3em;text-align:center;margin:2em 0 1.5em;}
h1 .num{display:block;font-size:0.8em;}
.b{margin:0 0 1.1em;padding-bottom:0.9em;border-bottom:0.5px solid #999;}
.jp{font-family:serif;font-size:1em;margin:0;text-indent:0;}
.zh{font-family:sans-serif;font-size:0.88em;margin:0.45em 0 0;padding-left:0.6em;border-left:3px solid #000;}
.vo{font-family:sans-serif;font-size:0.72em;margin:0.4em 0 0;padding-top:0.3em;border-top:0.5px dashed #000;line-height:1.6;}
.w{white-space:nowrap;margin-right:0.9em;}
"""
def xhtml(title, body):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="ja" lang="ja">
<head><meta charset="UTF-8"/><title>{E(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>{body}</body></html>'''
def vocab(v):
    o = []
    for x in filter(None, v.split(";")):
        k, r, m = (x.split("=", 2) + ["", ""])[:3]
        s = f"<b>{E(k)}</b>" + (f"（{E(r)}）" if r else "") + (f" {E(m)}" if m else "")
        o.append(f'<span class="w">{s}</span>')
    return " ".join(o)
pages = []
for sp in specs:
    ci, fs = sp.split(":"); ci = int(ci); c = chs[ci]; rows = {}
    for f in fs.split(","):
        for l in open(f, encoding="utf-8"):
            l = l.rstrip("\n")
            if l:
                a = l.split("\t"); rows[int(a[0])] = (a[1], a[2] if len(a) > 2 else "")
    title = f"{c['num']}　{c['name']}".strip()
    body = [f'<h1><span class="num">{E(c["num"])}</span>{E(c["name"])}</h1>']
    for i, p in enumerate(c["paras"]):
        zh, v = rows[i]
        b = f'<div class="b"><p class="jp">{E(p["t"])}</p><p class="zh">{E(zh)}</p>'
        if v: b += f'<p class="vo">{vocab(v)}</p>'
        body.append(b + "</div>")
    pages.append((f"ch{ci+1:02d}.xhtml", title, xhtml(title, "\n".join(body))))
uid = "urn:uuid:" + str(uuid.uuid4())
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
nav = xhtml("目次", '<nav epub:type="toc" id="toc"><h1>目次</h1><ol>' + "".join(
    f'<li><a href="{f}">{E(t)}</a></li>' for f, t, _ in pages) + "</ol></nav>")
man = "".join(f'<item id="c{i}" href="{f}" media-type="application/xhtml+xml"/>' for i, (f, _, _) in enumerate(pages))
spine = "".join(f'<itemref idref="c{i}"/>' for i in range(len(pages)))
cov_man = ('<item id="cover-img" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>'
           '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>') if has_cover else ""
cov_meta = '<meta name="cover" content="cover-img"/>' if has_cover else ""
cov_spine = '<itemref idref="cover"/>' if has_cover else ""
opf = f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="ja">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">{uid}</dc:identifier><dc:title>{E(meta["title"])}（日中對照）</dc:title>
<dc:creator>{E(meta["author"])}</dc:creator><dc:language>ja</dc:language><dc:language>zh-TW</dc:language>
<meta property="dcterms:modified">{now}</meta>{cov_meta}
</metadata>
<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="css" href="style.css" media-type="text/css"/>{cov_man}{man}</manifest>
<spine page-progression-direction="ltr">{cov_spine}<itemref idref="nav"/>{spine}</spine>
</package>'''
with zipfile.ZipFile(out, "w") as z:
    z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
    z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>', compress_type=zipfile.ZIP_DEFLATED)
    files = [("content.opf", opf), ("nav.xhtml", nav), ("style.css", css)] + [(f, d) for f, _, d in pages]
    if has_cover:
        files.append(("cover.xhtml", xhtml("表紙", '<div style="text-align:center"><img src="cover.jpg" alt="表紙" style="max-width:100%;max-height:100%"/></div>')))
        z.write(cover_path, "OEBPS/cover.jpg")
    for n, d in files:
        z.writestr("OEBPS/" + n, d, compress_type=zipfile.ZIP_DEFLATED)
# 驗證 XML
import xml.dom.minidom
with zipfile.ZipFile(out) as z:
    for n in z.namelist():
        if n.endswith((".xhtml", ".opf", ".xml")): xml.dom.minidom.parseString(z.read(n))
print(f"ok {out} chapters={len(pages)} xml=valid")
