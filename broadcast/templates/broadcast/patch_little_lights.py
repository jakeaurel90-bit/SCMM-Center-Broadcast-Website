"""Adds a "Little Lights" section next to Live Program, Adventist News, Announcements and Post.
Dashboard (index.html): new sidebar button, new "Publish to" choice, count, and "Move to section" choice.
Public page (viewer.html): new sidebar button, new tab, count.
Run in the folder with both files:  python patch_little_lights.py
Backups: *.little-backup.html (made once). A page that differs from expected is left unchanged."""
import shutil, sys, pathlib

CSS = r"""<!-- scmm-little:start -->
<style>
.section-nav button[data-section="little"]::before,.section-nav button[data-v="little"]::before{background:#f4a261}
#posts-container[data-tab="little"]{grid-template-columns:1fr;gap:16px}
#posts-container[data-tab="little"] .announcement-card.featured{grid-column:auto;border-left-width:5px;box-shadow:0 2px 10px rgba(60,50,20,.06)}
</style>
<!-- scmm-little:end -->
</head>"""

CATOF_OLD = r"""['live', 'news', 'announce', 'post'].includes(p.category)"""
CATOF_NEW = r"""['live', 'news', 'announce', 'little', 'post'].includes(p.category)"""

INDEX = [
    (r"""<button type="button" data-section="post">Post <span class="sub-count" id="count-post">0</span></button>""",
     r"""<button type="button" data-section="little">Little Lights <span class="sub-count" id="count-little">0</span></button>
                    <button type="button" data-section="post">Post <span class="sub-count" id="count-post">0</span></button>"""),
    (r"""<option value="post">Post</option>""",
     r"""<option value="little">Little Lights</option>
                            <option value="post">Post</option>"""),
    (r"""post: { name: 'Post', sub: 'Random posts and general updates.'""",
     r"""little: { name: 'Little Lights', sub: 'Posts and updates for Little Lights.', heading: '+ Add Little Lights Post', hint: 'Write the Little Lights post here, or paste a video link (optional)...', empty: 'No Little Lights posts yet. Publish the first one above.' },
            post: { name: 'Post', sub: 'Random posts and general updates.'"""),
    (CATOF_OLD, CATOF_NEW),
    (r"""const c = { live: 0, news: 0, announce: 0, post: 0 };""",
     r"""const c = { live: 0, news: 0, announce: 0, little: 0, post: 0 };"""),
    (r"""</head>""", CSS),
]

VIEWER = [
    (r"""<button type="button" data-v="post">Posts <em class="v-count-post">0</em></button>""",
     r"""<button type="button" data-v="little">Little Lights <em class="v-count-little">0</em></button>
                <button type="button" data-v="post">Posts <em class="v-count-post">0</em></button>"""),
    (r"""<button type="button" data-v="post" aria-selected="false">Posts <em class="v-count-post">0</em></button>""",
     r"""<button type="button" data-v="little" aria-selected="false">Little Lights <em class="v-count-little">0</em></button>
                <button type="button" data-v="post" aria-selected="false">Posts <em class="v-count-post">0</em></button>"""),
    (r"""post: { name: 'Posts', empty:""",
     r"""little: { name: 'Little Lights', empty: 'No Little Lights posts yet. Please check back soon.' },
            post: { name: 'Posts', empty:"""),
    (CATOF_OLD, CATOF_NEW),
    (r"""const by = { live: [], news: [], announce: [], post: [] };""",
     r"""const by = { live: [], news: [], announce: [], little: [], post: [] };"""),
    (r"""curTab === 'announce' ? 'Latest announcement' : 'Latest news'""",
     r"""curTab === 'announce' ? 'Latest announcement' : curTab === 'little' ? 'Latest Little Lights' : 'Latest news'"""),
    (r"""</head>""", CSS),
]

def patch(name, edits, marker):
    p = pathlib.Path(name)
    if not p.exists():
        print('Skipped (not in this folder):', name)
        return
    s = p.read_text(encoding='utf-8')
    if marker in s:
        print('Already patched:', name)
        return
    for old, new in edits:
        if s.count(old) != 1:
            print('NOT patched (%s differs from the one I saw). No exact match for:\n   %s' % (name, old[:70]))
            return
        s = s.replace(old, new, 1)
    bak = pathlib.Path(name.replace('.html', '.little-backup.html'))
    if not bak.exists():
        shutil.copy(p, bak)
    p.write_text(s, encoding='utf-8')
    print('Patched:', name)

patch('index.html', INDEX, 'data-section="little"')
patch('viewer.html', VIEWER, 'data-v="little"')
print('Done.')