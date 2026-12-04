"""
patch_mobile.py
Makes the public viewer.html comfortable on phones, so every post, video,
picture and comment can be read and used without pinching or sideways scrolling.

Run from your project folder:
    python patch_mobile.py
It patches both copies of viewer.html and saves a .bak backup of each first.
"""
import os
import shutil
import sys

DEFAULT_FILES = [
    "viewer.html",
    os.path.join("broadcast", "templates", "broadcast", "viewer.html"),
]
MARKER = "scmm-mobile:start"

CSS = r"""<!-- scmm-mobile:start -->
<style>
html{-webkit-text-size-adjust:100%}
body{overflow-x:hidden}
.announcement-card,.comment-item,.scripture-body{overflow-wrap:anywhere}
.announcement-card img,.announcement-card video,.announcement-card iframe{max-width:100%}
@media (max-width:768px){
 header{padding:12px 14px 12px 64px;padding-top:calc(12px + env(safe-area-inset-top));gap:10px;flex-wrap:wrap}
 .header-titles h1{font-size:16px}
 .header-titles h2{font-size:10px}
 #staffLoginLink{padding:6px 10px!important}
 .sidebar-toggle-btn{top:calc(10px + env(safe-area-inset-top));left:12px;width:44px;height:44px}
 .site-sidebar{width:min(82vw,290px);padding-top:env(safe-area-inset-top)}
 .viewer-body{padding:12px}
 .theme-banner{height:auto;min-height:140px;padding:18px;margin-bottom:14px}
 .theme-title{font-size:19px}
 .chronometer-enclosure{margin-bottom:14px}
 .chronometer-readout-time{font-size:22px}
 .video-container{height:auto;aspect-ratio:16/9}
 .announcement-card{padding:14px;border-radius:12px}
 .announcement-title{font-size:14px}
 .v-tabs{margin-left:-12px;margin-right:-12px;padding:0 12px 4px}
 .v-tabs button{min-height:44px}
 .hl-btn{min-height:44px}
 .comment-form input,.comment-form textarea,.comment-edit-textarea{font-size:16px}
 .comment-form button{min-height:44px;width:100%}
 #enable-notifs-btn{min-height:48px}
 .sync-status{padding-bottom:calc(20px + env(safe-area-inset-bottom))}
}
</style>
<!-- scmm-mobile:end -->
</head>"""

EDITS = [
    ('<meta name="viewport" content="width=device-width, initial-scale=1.0">',
     '<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">'),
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
        print("    (nothing was changed in this file)")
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
    print("Making the viewer page phone-friendly...")
    ok = all([patch(p) for p in files])
    print("Done." if ok else "Finished with problems, see above.")