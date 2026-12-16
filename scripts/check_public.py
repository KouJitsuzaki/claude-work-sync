"""公開前チェック。使い方: python scripts/check_public.py
社名・人名など公開できない語は .private-words.txt（1行1語、git の対象外）に書くと、それも調べる。"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
PATTERNS = {
    "メールアドレス": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "電話番号": r"(?<!\d)0\d{1,4}-\d{1,4}-\d{3,4}(?!\d)|(?<!\d)0[789]0\d{8}(?!\d)",
    "金額": r"\d[\d,]*\s?(円|万円|千円)|[¥￥]\s?\d",
    "鍵・トークン": r"sk-[\w-]{20,}|gh[pousr]_\w{20,}|github_pat_\w+|AIza[\w-]{30,}|xox[abp]-[\w-]{10,}",
    "社内資料のURL": r"(docs|drive|sheets)\.google\.com/\S+|notion\.(so|com)/\S+",
    "個人のパス": r"[A-Z]:[\\/]Users[\\/]\w+|/Users/\w+|/home/\w+",
}
words = ROOT / ".private-words.txt"
if words.exists():
    for w in words.read_text(encoding="utf-8").split():
        PATTERNS[f"公開しない語（{w[:1]}…）"] = re.escape(w)

files = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard"],
                       cwd=ROOT, capture_output=True, encoding="utf-8", check=True).stdout.splitlines()
bad = []
for f in files:
    for n, line in enumerate((ROOT / f).read_text(encoding="utf-8").splitlines(), 1):
        if f == "scripts/check_public.py":
            continue
        bad += [f"{f}:{n} {k}" for k, p in PATTERNS.items() if re.search(p, line, re.I)]

start = (ROOT / "START.md").read_text(encoding="utf-8")
v = re.search(r"手順書 (v[\d.]+)）", start).group(1)
if not start.rstrip().endswith(f"END-OF-START {v}"):
    bad.append("START.md 末尾の版の印が違う")
# 公開する時だけ（--release）：貼る文が固定した commit の START.md と、今の START.md が同じか
if "--release" in sys.argv:
    m = re.search(r"claude-work-sync/([0-9a-f]{40})/START\.md", (ROOT / "README.md").read_text(encoding="utf-8"))
    pinned = m and subprocess.run(["git", "show", f"{m[1]}:START.md"], cwd=ROOT, capture_output=True, encoding="utf-8").stdout
    if pinned != start:
        bad.append("README の貼る文が指す START.md が、今の START.md と違う")
print("\n".join(bad) or f"公開前チェック: 問題なし（{v}、{len(files)}ファイル）")
sys.exit(bool(bad))
