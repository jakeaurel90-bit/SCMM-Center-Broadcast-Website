"""
patch_dashboard_posts.py
Tidies how posts are arranged in the ADMIN dashboard (index.html):
  - posts sit in a neat grid: one column on narrow screens, two or three on wide ones
  - cards in the same row are the same height, with the date pinned to the bottom
  - the title takes the left of each card; "Move to" and "Delete" stay together on the right
    (they wrap under the title on narrow cards instead of squeezing it)
  - a post that is only a link no longer repeats the raw link above its video
  - the big "Open the live stream directly: https://..." box becomes a short button
  - big pictures are capped in height

Run from your project folder (after patch_sections.py, which you already ran):
    python "patch dashboard posts.py"      (use the exact name your browser saved)
It patches both copies of index.html and saves a .bak backup of each first.
"""
import os
import shutil
import sys

DEFAULT_FILES = [
    "index.html",
    os.path.join("broadcast", "templates", "broadcast", "index.html"),
]
MARKER = "scmm-dash-posts:start"

CSS = r"""<!-- scmm-dash-posts:start -->
<style>
#posts-container{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:16px;align-items:stretch}
#posts-container .announcement-card{display:flex;flex-direction:column;min-width:0;margin-bottom:0}
#posts-container .announcement-card > div:last-child{margin-top:auto!important;padding-top:10px}
.announcement-card-header{align-items:flex-start}
.announcement-title{flex:1 1 180px;min-width:0;overflow-wrap:anywhere;line-height:1.3}
.post-actions{flex:none}
.scripture-body:empty{display:none}
.announcement-card,.scripture-body{overflow-wrap:anywhere}
.announcement-card > img{max-height:420px;object-fit:contain;background:#f1ead6}
.open-link{margin-top:10px;padding:10px 12px;background:#0b2545;border-radius:8px;text-align:center}
.open-link a{font-size:13px!important}
</style>
<!-- scmm-dash-posts:end -->
</head>"""

EDITS = [
    ("${isLive ? '' : esc(post.content)}",
     "${isLive || /^https?:\\/\\/\\S+$/.test((post.content || '').trim()) ? '' : esc(post.content)}"),
    ('<div style="margin-top: 12px; padding: 12px; background: #0b2545; border-radius: 6px; text-align: center;">',
     '<div class="open-link">'),
    ("Open the live stream directly: ${esc(directUrl)}",
     "Open on ${/facebook|fb\\.watch/.test(directUrl) ? 'Facebook' : /youtu/.test(directUrl) ? 'YouTube' : 'the original page'} &#8599;"),
    ("</head>", CSS),
]


def patch(path):
    if not os.path.exists(path):
        print(f"  skipped (not found): {path}")
        return True
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if MARKER in text:
        print(f"  already patched: {path}")
        return True
    problems = []
    for old, _ in EDITS:
        n = text.count(old)
        if n != 1:
            problems.append((old.strip().splitlines()[0][:70], n))
    if problems:
        print(f"  NOT patched: {path}")
        for snippet, n in problems:
            print(f"    expected 1 match, found {n}: {snippet}")
        print("    (nothing was changed in this file; if the first line mentions isLive, run patch_sections.py first)")
        return False
    for old, new in EDITS:
        text = text.replace(old, new, 1)
    shutil.copy2(path, path + ".bak")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"  patched: {path}  (backup: {path}.bak)")
    return True


if __name__ == "__main__":
    files = sys.argv[1:] or DEFAULT_FILES
    print("Tidying the dashboard posts...")
    ok = all([patch(p) for p in files])
    print("Done." if ok else "Finished with problems, see above.")