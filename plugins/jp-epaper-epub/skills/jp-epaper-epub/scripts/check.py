"""檢查某章翻譯 TSV
用法: python3 check.py workdir/chapters.json 章index a.tsv [b.tsv ...]
TSV 每行: 段落index<TAB>中文<TAB>漢字=よみ=中文;...
檢查：每段都有中文、難字（辭書形）語幹出現在該段日文、同段 key 不重複（不同段可重複標）
"""
import json, re, sys
def stem(k):
    t = re.sub(r'[ぁ-ゖー]+$', '', k)
    return t or k[:max(2, len(k) - 1)]
chs = json.load(open(sys.argv[1], encoding="utf-8")); ci = int(sys.argv[2]); c = chs[ci]
rows = {}
for f in sys.argv[3:]:
    for l in open(f, encoding="utf-8"):
        l = l.rstrip("\n")
        if l:
            a = l.split("\t"); rows[int(a[0])] = (a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else "")
bad, n = [], 0
for i, p in enumerate(c["paras"]):
    zh, v = rows.get(i, ("", "")); seen = set()
    if not zh.strip(): bad.append((i, "缺中文"))
    for x in filter(None, v.split(";")):
        k = x.split("=")[0]; n += 1
        if stem(k) not in p["t"]: bad.append((i, "語幹不在句中", k))
        if k in seen: bad.append((i, "重複", k))
        seen.add(k)
extra = [i for i in rows if i >= len(c["paras"])]
if extra: bad.append(("多出的index", extra))
print(f"chapter {ci} paras={len(c['paras'])} vocab={n} problems={len(bad)}")
for b in bad: print("  ", b)
sys.exit(1 if bad else 0)
