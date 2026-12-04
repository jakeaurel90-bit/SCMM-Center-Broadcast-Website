"""
patch_responsive.py
Makes the website adjust itself to whatever screen is used: phone, tablet or laptop.

viewer.html (public page)
  - phone: one column, menu button for the sidebar
  - tablet: menu button until the screen is wide enough for the sidebar
  - laptop and larger: sidebar always visible, posts and videos in two columns,
    the latest item shown full width at the top
  - videos always keep a 16:9 shape, banners and spacing scale with the screen
index.html (admin dashboard)
  - the right-hand panel drops below the posts on narrower screens
  - menu button for the sidebar on tablets and phones

Run from your project folder:
    python patch_responsive.py
It patches both copies of each page and saves a .bak backup of each first.
Run patch_mobile.py first if you have not (it is safe to run in either order).
"""
import os
import shutil
import sys

BT = os.path.join("broadcast", "templates", "broadcast")
DEFAULT_FILES = [
    "viewer.html", os.path.join(BT, "viewer.html"),
    "index.html", os.path.join(BT, "index.html"),
]
MARKER = "scmm-responsive:start"

VIEWER_CSS = r"""<!-- scmm-responsive:start -->
<style>
.viewer-body{max-width:1100px;padding:clamp(12px,3vw,24px)}
#posts-container{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:16px;align-items:start}
#posts-container .announcement-card{margin-bottom:0}
#posts-container .announcement-card.featured{grid-column:1/-1}
.video-container{height:auto;aspect-ratio:16/9}
.theme-banner{height:auto;min-height:clamp(140px,22vw,220px)}
.v-hl,.scripture-display-rack{grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}
.site-sidebar{height:100dvh}
@media (max-width:900px){
 .site-sidebar{transform:translateX(-100%);width:min(82vw,290px)}
 .site-sidebar.open{transform:translateX(0)}
 .sidebar-toggle-btn{display:block}
 .site-main-content{margin-left:0}
 header{padding-left:64px}
}
</style>
<!-- scmm-responsive:end -->
</head>"""

DASH_CSS = r"""<!-- scmm-responsive:start -->
<style>
.dashboard-grid>*,.left-column-group{min-width:0}
.video-container{height:auto;aspect-ratio:16/9}
.theme-banner{height:auto;min-height:clamp(140px,20vw,200px)}
.scripture-display-rack{grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}
.announcement-card-header{flex-wrap:wrap;gap:8px}
.sidebar-brand{height:100dvh}
@media (max-width:1100px){
 .dashboard-grid{grid-template-columns:1fr}
}
@media (max-width:900px){
 .sidebar-brand{transform:translateX(-100%)}
 .sidebar-brand.open{transform:translateX(0)}
 .sidebar-toggle-btn{display:block}
 .main-workspace{margin-left:0}
 header{padding:12px 14px 12px 64px;flex-wrap:wrap;gap:10px}
 .dashboard-grid{padding:12px}
}
</style>
<!-- scmm-responsive:end -->
</head>"""


def patch(path):
    if not os.path.exists(path):
        print(f"  skipped (not found): {path}")
        return True
    css = DASH_CSS if os.path.basename(path) == "index.html" else VIEWER_CSS
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if MARKER in text:
        print(f"  already patched: {path}")
        return True
    if text.count("</head>") != 1:
        print(f"  NOT patched: {path}  (expected one </head>, found {text.count('</head>')}; nothing changed)")
        return False
    text = text.replace("</head>", css, 1)
    shutil.copy2(path, path + ".bak")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"  patched: {path}  (backup: {path}.bak)")
    return True


if __name__ == "__main__":
    files = sys.argv[1:] or DEFAULT_FILES
    print("Making the pages adjust to phone, tablet and laptop...")
    ok = all([patch(p) for p in files])
    print("Done." if ok else "Finished with problems, see above.")