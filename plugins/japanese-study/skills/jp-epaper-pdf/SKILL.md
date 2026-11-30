---
name: "jp-epaper-pdf"
description: "Roy 給日文內容（字幕、文章、翻譯練習 HTML）要做成 mooInk 日中對照 PDF 時使用；N3 以上難字，字幕預設標時間軸。"
---

# 日中對照 電子書閱讀器 PDF

Roy 用 Readmoo mooInk Nana（7 吋黑白電子紙）學日文。他給內容，你產出一份可直接上傳 Readmoo 的 PDF。

## 版面（已定案，不要改）
- 奇數頁：日文句子表格（編號＋句子），明朝體
- 偶數頁：同編號中文翻譯；該句難字以小字列在翻譯下方，格式「漢字（よみ）中文意思」，中間用細短虛線（0.5pt dashed）分隔
- 中文頁頁首黑底白字；日文頁不放任何讀音
- 來源是有時間戳記的字幕時：每句開始時間（如 6:23）以 6pt 小字標在編號下方（日文頁、中文頁都標）— 預設就加
- 頁面 105×140mm，每個 Part 從新頁開始；分頁由腳本先用 Chrome 實際量每列高度再裝頁（最多 7 句），不靠估算
- 字型必須以 TrueType 嵌入（不可有 Type 3，否則 Readmoo 轉檔失敗）— 腳本已處理

## 流程
1. **取得內容**
   - 純日文：自己翻成自然的台灣繁體中文
   - 已有日中對照（例如他的翻譯練習 HTML 裡的 `const DATA`）：用 Python 解析，沿用原翻譯
   - 有章節/Part 的話保留為 `# 標題` 行（標題格式建議 `Part 1｜主題 〔時間〕`）
   - 字幕檔（每段以 `6s<TAB>` 或 `1:05<TAB>` 開頭、讀音行和漢字行交錯）：去掉讀音重組成句子；音效（♪、（鼻をすする音））和單獨的「え？」「うん」可省略；說話者標記照原字幕保留
   - 時間軸：用程式依序比對（每段字幕的行串起來、去空白標點；拿句子去掉說話者後的 5→2 字片段，在目前位置後約 12 段內找），秒數寫成 `0:07`；列出全部結果目測，短句（え？、昨日？）容易對錯要手動修
2. **斷句**：超過約 50 字的句子在逗號、轉折處切開，中文翻譯對應切開（中文可為了對齊稍微調整語序，但不改意思；原譯明顯錯字可順手修）。用程式檢查：每個 Part 切開後的日文串接起來必須等於原文。
3. **挑難字（讀音＋中文）**：標準是 N3 以上：挑 N3 以上或少見的詞（如 節制、交際、遊歩道、凝り固まる、開き直る），不要標 N4 以下的基本字（如 毎日、天気、仕事、大丈夫）。每個都附簡短中文意思（2～8 字，可用頓號列兩個意思）。慣用語、口語、片假名/平假名詞也可以挑（如 ズバリ、ノルマ、おざなり），這類不寫讀音只寫中文。同一詞在同一 Part 只在第一次出現時標。key 必須是句中實際出現的字串（可用語幹，如 `逸れ=そ=偏離`）。用程式檢查 key 都在句中、同 Part 無重複。
4. **寫 TSV**：每行 `日文<TAB>中文<TAB>漢字=よみ=中文;漢字=よみ=中文<TAB>時間`；假名詞寫成 `ノルマ==業績指標`（讀音留空）；沒有時間軸第 4 欄留空
5. **產生 PDF**：把下方腳本寫成檔案執行 `python3 jp_epaper_pdf.py input.tsv 檔名_日中對照.pdf`
   - 確認輸出 `type3=False`，且頁數等於 expected
   - 抽一兩頁用 `pdftoppm -r 90 -png -f N -l N` 看一下
6. **交付**：用 SendUserFile 傳 PDF。回覆簡短：句數、頁數、斷了幾句、標了多少難字，請他告訴你要增減哪些。

## 注意
- 回覆要短，只講重點（Roy 不喜歡長文）
- 檔名用內容標題，例如 `內向的な自分との付き合い方_日中對照.pdf`
- 需要 fontTools、google-chrome、poppler（pdffonts/pdfinfo/pdftoppm）；缺的話先安裝（pip 要加 --break-system-packages）

## 腳本 jp_epaper_pdf.py

```python
"""日中對照 電子書閱讀器 PDF（mooInk Nana 7 吋）
用法: python3 jp_epaper_pdf.py input.tsv output.pdf
input.tsv:
  # Part 1｜標題        ← 新 Part，從新頁開始（可省略）
  日文<TAB>中文<TAB>漢字=よみ=中文;漢字=よみ=中文<TAB>時間（可省略，如 6:23）
  （中文可省略：漢字=よみ；片假名/平假名詞可省略讀音：ノルマ==業績指標）
奇數頁=日文；偶數頁=中文＋難字讀音與字義（細短虛線分隔）。
分頁：先用 Chrome 實際量每列高度，再裝頁（不靠估算）。
字型轉成 TrueType 嵌入（避免 Type 3，Readmoo 才能轉檔）。
"""
import html, json, os, re, subprocess, sys, tempfile
from fontTools.ttLib import TTCollection, newTable
from fontTools import subset
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

src, out = sys.argv[1], os.path.abspath(sys.argv[2])
MAX_PER_PAGE = 7
PAGE_H = 128.0      # mm，section 高度（140 - 上下邊界 6mm×2）
SAFETY = 1.5        # mm，保留餘裕
E = html.escape
CHROME = ["google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files"]

# ---------- 讀取 ----------
parts = [["", []]]
TIMES = []
raw = open(src, encoding="utf-8").read()
for line in raw.splitlines():
    if not line.strip():
        continue
    if line.startswith("# "):
        parts.append([line[2:].strip(), []]); continue
    jp, zh, rd, tm = (line.split("\t") + ["", "", ""])[:4]
    TIMES.append(tm.strip())
    reads = [tuple((x.split("=", 2) + ["", ""])[:3]) for x in rd.split(";") if "=" in x]
    parts[-1][1].append((jp.strip(), zh.strip(), reads))
parts = [p for p in parts if p[1]]

# ---------- 字型：子集化 + 轉 TrueType ----------
work = tempfile.mkdtemp()
chars = "".join(sorted(set(raw + open(__file__, encoding="utf-8").read()
                           + "0123456789（）｜–/ 　")))
FONTS = [("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "Noto Sans CJK TC", "sans-tc.ttf"),
         ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "Noto Sans CJK TC", "sans-tc-bold.ttf"),
         ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "Noto Sans CJK JP", "sans-jp.ttf"),
         ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Medium.ttc", "Noto Serif CJK JP", "serif-jp.ttf")]
for path, fam, name in FONTS:
    font = next(f for f in TTCollection(path).fonts if f["name"].getDebugName(1).startswith(fam))
    o = subset.Options(); o.layout_features = ["*"]; o.name_IDs = ["*"]
    s = subset.Subsetter(o); s.populate(text=chars); s.subset(font)
    gs, order = font.getGlyphSet(), font.getGlyphOrder()
    glyf = newTable("glyf"); glyf.glyphOrder = order; glyf.glyphs = {}
    for g in order:
        pen = TTGlyphPen(gs); gs[g].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf.glyphs[g] = pen.glyph()
    font["glyf"] = glyf; font["loca"] = newTable("loca"); del font["CFF "]
    if "VORG" in font: del font["VORG"]
    m = font["maxp"]; m.tableVersion = 0x00010000
    for a in ("maxTwilightPoints","maxStorage","maxFunctionDefs","maxInstructionDefs","maxStackElements",
              "maxSizeOfInstructions","maxComponentElements","maxPoints","maxContours",
              "maxCompositePoints","maxCompositeContours","maxComponentDepth"):
        setattr(m, a, 0)
    m.maxZones = 1
    font["head"].indexToLocFormat = 0; font["head"].glyphDataFormat = 0
    font["post"].formatType = 3.0; font.sfntVersion = "\x00\x01\x00\x00"
    font.save(os.path.join(work, name))

css = f"""
@font-face {{ font-family:'R-TC'; src:url('file://{work}/sans-tc.ttf'); font-weight:400; }}
@font-face {{ font-family:'R-TC'; src:url('file://{work}/sans-tc-bold.ttf'); font-weight:700; }}
@font-face {{ font-family:'R-JP'; src:url('file://{work}/sans-jp.ttf'); }}
@font-face {{ font-family:'R-SERIF'; src:url('file://{work}/serif-jp.ttf'); }}
""" + """
@page { size: 105mm 140mm; margin: 6mm; }
* { box-sizing: border-box; }
body { margin: 0; color: #000; font-family: 'R-TC'; }
section { page-break-after: always; height: 128mm; display: flex; flex-direction: column; }
section:last-child { page-break-after: auto; }
.hd { font-size: 8.5pt; font-weight: 700; border-bottom: 1.5pt solid #000; padding-bottom: 1.5mm; margin-bottom: 1mm; }
.zh .hd { background: #000; color: #fff; padding: 1mm 2mm; border: none; }
table { width: 100%; border-collapse: collapse; flex: 1; }
tr { border-bottom: 0.6pt solid #000; }
td { vertical-align: middle; padding: 1.6mm 0; }
.tm { display:block; font-size:6pt; font-weight:400; line-height:1.1; }
td.n { width: 7mm; font-weight: 700; font-size: 10pt; }
td.t { font-size: 12.5pt; line-height: 1.5; }
.jp td.t { font-family: 'R-SERIF'; }
.w { white-space: nowrap; }
.y { font-size: 0.85em; margin-left: 1.2mm; }
.y::before { content: "（"; } .y::after { content: "）"; }
.m { font-family: 'R-TC'; margin-left: 1mm; }
.sub { font-family: 'R-JP'; font-size: 9pt; margin-top: 1mm; padding-top: 0.8mm; line-height: 1.5;
       border-top: 0.5pt dashed #000; }
"""

def reads_html(rd):
    out = []
    for k, v, m in rd:
        s = f"<span class='w'>{E(k)}"
        if v and v != k: s += f"<span class='y'>{E(v)}</span>"
        if m: s += f"<span class='m'>{E(m)}</span>"
        out.append(s + "</span>")
    return "　".join(out)
def zh_cell(zh, rd):
    return E(zh) + (f"<div class='sub'>{reads_html(rd)}</div>" if rd else "")
def section(cls, title, rows):
    trs = "".join(f'<tr><td class="n">{n}<span class="tm">{TIMES[n-1] if n-1 < len(TIMES) else ""}</span></td><td class="t">{t}</td></tr>' for n, t in rows)
    return f'<section class="{cls}"><div class="hd">{title}</div><table>{trs}</table></section>'
def page_html(body, extra_css=""):
    return f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{css}{extra_css}</style></head><body>{body}</body></html>'

# ---------- 量高度 ----------
items = [it for _, its in parts for it in its]
mcss = "body{width:93mm} section{height:auto;page-break-after:auto} table{flex:none}"
hd = "日本語 ｜ Part 10｜100–107　　10/10"
mbody = (section("jp", hd, [(len(items), E(jp)) for jp, _, _ in items])
         + section("zh", "中文翻譯 " + hd[4:], [(len(items), zh_cell(zh, rd)) for _, zh, rd in items])
         + """<script>document.fonts.ready.then(()=>{const r={};
for(const c of ['jp','zh']){const s=document.querySelector('section.'+c);
r[c+'_hd']=s.querySelector('.hd').getBoundingClientRect().height;
r[c]=[...s.querySelectorAll('tr')].map(t=>t.getBoundingClientRect().height);}
const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(r);document.body.appendChild(p);});</script>""")
mh = os.path.join(work, "m.html"); open(mh, "w", encoding="utf-8").write(page_html(mbody, mcss))
dom = subprocess.run(CHROME + ["--virtual-time-budget=10000", "--dump-dom", "file://" + mh],
                     capture_output=True, text=True, check=True).stdout
meas = json.loads(html.unescape(re.search(r'<pre id="out">(.*?)</pre>', dom, re.S).group(1)))
px = 25.4 / 96
hj = [h * px for h in meas["jp"]]; hz = [h * px for h in meas["zh"]]
head = max(meas["jp_hd"], meas["zh_hd"]) * px + 1  # + margin-bottom 1mm
budget = PAGE_H - head - SAFETY

# ---------- 分頁 ----------
def paginate(idxs):
    pages, cur, a, b = [], [], 0, 0
    for i in idxs:
        if cur and (a + hj[i] > budget or b + hz[i] > budget or len(cur) >= MAX_PER_PAGE):
            pages.append(cur); cur, a, b = [], 0, 0
        cur.append(i); a += hj[i]; b += hz[i]
    if cur: pages.append(cur)
    return pages

pages, num, gi = [], 0, 0
for ptitle, its in parts:
    short = ptitle.split("｜")[0] + "｜" if ptitle else ""
    chunks = paginate(range(gi, gi + len(its)))
    for p, ch in enumerate(chunks, start=1):
        rows = [(i + 1, items[i]) for i in ch]
        tag = f"｜ {short}{rows[0][0]}–{rows[-1][0]}　　{p}/{len(chunks)}"
        pages.append(section("jp", f"日本語 {tag}", [(n, E(jp)) for n, (jp, _, _) in rows]))
        pages.append(section("zh", f"中文翻譯 {tag}", [(n, zh_cell(zh, rd)) for n, (_, zh, rd) in rows]))
    gi += len(its)
num = gi

# ---------- HTML → PDF ----------
h = os.path.join(work, "a.html"); open(h, "w", encoding="utf-8").write(page_html("".join(pages)))
subprocess.run(CHROME + ["--no-pdf-header-footer", f"--print-to-pdf={out}", "file://" + h],
               check=True, capture_output=True)

# ---------- 檢查 ----------
fonts = subprocess.run(["pdffonts", out], capture_output=True, text=True).stdout
info = subprocess.run(["pdfinfo", out], capture_output=True, text=True).stdout
n_pages = int(next(l.split()[-1] for l in info.splitlines() if l.startswith("Pages")))
print(f"ok {out}  sentences={num}  pages={n_pages} (expected {len(pages)})  "
      f"type3={'Type 3' in fonts}")
if n_pages != len(pages): print("WARNING: 頁數不符，可能有頁面溢出")
if "Type 3" in fonts: print("WARNING: 有 Type 3 字型，Readmoo 可能轉檔失敗")
```