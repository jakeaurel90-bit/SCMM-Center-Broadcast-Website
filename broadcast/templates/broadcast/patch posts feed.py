"""
patch_news_feed.py
Makes the ADVENTIST NEWS section look like the Posts section: one news item per row,
full width, in the same plain style, instead of a grid of cards on laptops and larger screens.
The "Latest news" and "New" badges stay, so viewers can still see what is newest.

Works on both the public viewer.html and the admin dashboard index.html.
Only the Adventist News section changes.

Run from your project folder (the scripts are saved in broadcast\\templates\\broadcast\\):
    python "broadcast\\templates\\broadcast\\patch news feed.py"     (use the exact name your browser saved)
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
MARKER = "scmm-news-feed:start"

CSS = r"""<!-- scmm-news-feed:start -->
<style>
#posts-container[data-tab="news"]{grid-template-columns:1fr;gap:16px}
#posts-container[data-tab="news"] .announcement-card.featured{grid-column:auto;border-left-width:5px;box-shadow:0 2px 10px rgba(60,50,20,.06)}
</style>
<!-- scmm-news-feed:end -->
</head>"""


def patch(path):
    if not os.path.exists(path):
        print(f"  skipped (not found): {path}")
        return True
    is_dash = os.path.basename(path) == "index.html"
    anchor = "updateSectionCounts(posts);" if is_dash else "updateHighlights(posts);"
    tab_line = "container.dataset.tab = " + ("currentSection;" if is_dash else "curTab;")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if MARKER in text:
        print(f"  already patched: {path}")
        return True
    if text.count("</head>") != 1:
        print(f"  NOT patched: {path}  (expected one </head>, found {text.count('</head>')}; nothing changed)")
        return False
    if "container.dataset.tab" not in text:
        if text.count(anchor) != 1:
            earlier = "patch_sections.py" if is_dash else "patch_viewer.py"
            print(f"  NOT patched: {path}  (could not find {anchor}; run {earlier} on it first; nothing changed)")
            return False
        text = text.replace(anchor, anchor + "\n            " + tab_line, 1)
    text = text.replace("</head>", CSS, 1)
    shutil.copy2(path, path + ".bak")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"  patched: {path}  (backup: {path}.bak)")
    return True


if __name__ == "__main__":
    files = sys.argv[1:] or DEFAULT_FILES
    print("Making Adventist News a normal one-per-row feed...")
    ok = all([patch(p) for p in files])
    print("Done." if ok else "Finished with problems, see above.")