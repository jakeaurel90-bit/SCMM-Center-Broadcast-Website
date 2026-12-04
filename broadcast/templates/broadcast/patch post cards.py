"""
patch_post_cards.py
Makes every post in the POSTS section stand out as its own card, on both the public
viewer.html and the admin dashboard index.html:
  - a white card with a gold top bar, rounded corners and a clear shadow
  - more space between cards
  - a bigger title with a divider under it
  - the date shown as a footer line, separated from the post
  - the card lifts slightly when you hover over it (or tap it, on a phone)
Only the Posts section is changed. Live Program, Adventist News and Announcements keep their look.

Run from your project folder (the scripts are saved in broadcast\\templates\\broadcast\\):
    python "broadcast\\templates\\broadcast\\patch post cards.py"     (use the exact name your browser saved)
It patches both copies of each page and saves a .bak backup of each first.
"""
import os
import shutil
import sys

BT = os.path.join("broadcast", "templates", "broadcast")
DEFAULT_FILES = [
    "viewer.html", os.path.join(BT, "viewer.html"),
    "index.html", os.path.join(BT, "index.html"),
]
MARKER = "scmm-post-cards:start"

CSS = r"""<!-- scmm-post-cards:start -->
<style>
#posts-container[data-tab="post"]{gap:22px}
#posts-container[data-tab="post"] .announcement-card{background:#fff;border:1px solid var(--line);border-top:5px solid var(--accent-gold);border-radius:16px;padding:20px;box-shadow:0 6px 18px rgba(40,50,30,.12);transition:transform .15s ease,box-shadow .15s ease}
#posts-container[data-tab="post"] .announcement-card:hover{transform:translateY(-3px);box-shadow:0 12px 28px rgba(40,50,30,.18)}
#posts-container[data-tab="post"] .announcement-card-header{border-bottom:2px solid var(--line);padding-bottom:10px;margin-bottom:14px}
#posts-container[data-tab="post"] .announcement-title{font-size:17px;letter-spacing:.2px}
#posts-container[data-tab="post"] .scripture-body{font-size:14.5px;line-height:1.6}
#posts-container[data-tab="post"] .announcement-card > div:last-child{border-top:1px solid var(--line);color:#6b6a55!important;font-size:11px!important;font-weight:600}
@media (prefers-reduced-motion:reduce){
 #posts-container[data-tab="post"] .announcement-card{transition:none}
 #posts-container[data-tab="post"] .announcement-card:hover{transform:none}
}
</style>
<!-- scmm-post-cards:end -->
</head>"""

VIEWER = [
    ("updateHighlights(posts);", "updateHighlights(posts);\n            container.dataset.tab = curTab;"),
    ("</head>", CSS),
]
DASH = [
    ("updateSectionCounts(posts);", "updateSectionCounts(posts);\n            container.dataset.tab = currentSection;"),
    ("</head>", CSS),
]


def patch(path):
    if not os.path.exists(path):
        print(f"  skipped (not found): {path}")
        return True
    is_dash = os.path.basename(path) == "index.html"
    edits = DASH if is_dash else VIEWER
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if MARKER in text:
        print(f"  already patched: {path}")
        return True
    problems = []
    for old, _ in edits:
        n = text.count(old)
        if n != 1:
            problems.append((old, n))
    if problems:
        earlier = "patch_sections.py" if is_dash else "patch_viewer.py"
        print(f"  NOT patched: {path}")
        for snippet, n in problems:
            print(f"    expected 1 match, found {n}: {snippet}")
        print(f"    (nothing was changed in this file; run {earlier} on it first if it is missing the sections)")
        return False
    for old, new in edits:
        text = text.replace(old, new, 1)
    shutil.copy2(path, path + ".bak")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"  patched: {path}  (backup: {path}.bak)")
    return True


if __name__ == "__main__":
    files = sys.argv[1:] or DEFAULT_FILES
    print("Making each post stand out...")
    ok = all([patch(p) for p in files])
    print("Done." if ok else "Finished with problems, see above.")