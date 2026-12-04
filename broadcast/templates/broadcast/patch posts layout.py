"""
patch_posts_layout.py
Tidies how posts are arranged on the public viewer.html:
  - cards in the same row are the same height, so no ragged gaps
  - the "Published" date always sits at the bottom of its card
  - a post that is only a link no longer repeats the raw link above its video
  - the big "Open the live stream directly: https://..." box becomes a short
    "Open on Facebook" button (the link still works as a fallback)
  - big pictures are capped in height so one tall picture cannot stretch a row

Run from your project folder (after patch_viewer.py, which you already ran):
    python "broadcast\\templates\\broadcast\\patch posts layout.py"   (or wherever the file is saved)
It patches both copies of viewer.html and saves a .bak backup of each first.
"""
import os
import shutil
import sys

DEFAULT_FILES = [
    "viewer.html",
    os.path.join("broadcast", "templates", "broadcast", "viewer.html"),
]
MARKER = "scmm-posts-layout:start"

CSS = r"""<!-- scmm-posts-layout:start -->
<style>
#posts-container{align-items:stretch}
#posts-container .announcement-card{display:flex;flex-direction:column;min-width:0}
#posts-container .announcement-card > div:last-child{margin-top:auto!important;padding-top:10px}
.scripture-body:empty{display:none}
.announcement-card > img{max-height:420px;object-fit:contain;background:#f1ead6}
.open-link{margin-top:10px;padding:10px 12px;background:#0b2545;border-radius:8px;text-align:center}
.open-link a{font-size:13px!important}
</style>
<!-- scmm-posts-layout:end -->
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
        print("    (nothing was changed in this file; if the first line mentions isLive, run patch_viewer.py first)")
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
    print("Tidying the posts layout...")
    ok = all([patch(p) for p in files])
    print("Done." if ok else "Finished with problems, see above.")