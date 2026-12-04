"""
patch_sections.py
Adds the sidebar sections (Live Program, Adventist News, Post) to the EXISTING
index.html dashboard. Nothing is rebuilt: Firebase, Cloudinary, login, push
notifications and the click-to-play videos stay exactly as they are.

Run from your project folder (C:\\Users\\Jake\\Desktop\\SCMM website):
    python patch_sections.py
It patches both copies of index.html and saves a .bak backup of each first.
"""
import os
import shutil
import sys

DEFAULT_FILES = [
    "index.html",
    os.path.join("broadcast", "templates", "broadcast", "index.html"),
]
MARKER = "scmm-sections:start"

CSS = r"""
<!-- scmm-sections:start -->
<style>
.section-nav{display:flex;flex-direction:column;margin:2px 14px 8px 30px;border-left:1px solid rgba(255,255,255,.18)}
.section-nav button{display:flex;align-items:center;gap:8px;background:none;border:0;border-radius:8px;color:#d9efe6;padding:9px 12px;margin:1px 0 1px 8px;font-size:12.5px;text-align:left;cursor:pointer}
.section-nav button::before{content:"";width:8px;height:8px;border-radius:50%;background:#7fd1b4;flex:none}
.section-nav button[data-section="live"]::before{background:#ff6b6b}
.section-nav button[data-section="news"]::before{background:var(--accent-gold)}
.section-nav button:hover{background:rgba(255,255,255,.1);color:#fff}
.section-nav button.active{background:rgba(255,255,255,.16);color:#fff;font-weight:700}
.section-nav button:focus-visible{outline:2px solid var(--accent-gold);outline-offset:1px}
.sub-count{margin-left:auto;font-size:11px;background:rgba(0,0,0,.25);border-radius:10px;padding:1px 8px}
.section-head{padding:0 2px}
.section-head h2{font-size:22px;color:var(--green)}
.section-head p{font-size:13px;color:#6b6a55;margin-top:2px}
.post-creation-panel select{width:100%;padding:12px 16px;margin-bottom:12px;background:#fff8ea;border:1px solid var(--line);border-radius:6px;color:var(--ink);font-size:14px}
.post-actions{display:flex;align-items:center;gap:8px}
.move-select{font-size:11px;padding:5px 6px;border:1px solid var(--line);border-radius:4px;background:#fff8ea;color:var(--ink)}
</style>
<!-- scmm-sections:end -->"""

NAV = r"""
                <div class="section-nav" id="sectionNav" role="group" aria-label="Dashboard sections">
                    <button type="button" data-section="live">Live Program <span class="sub-count" id="count-live">0</span></button>
                    <button type="button" data-section="news">Adventist News <span class="sub-count" id="count-news">0</span></button>
                    <button type="button" data-section="post">Post <span class="sub-count" id="count-post">0</span></button>
                </div>"""

HEAD = r"""<div class="section-head">
                        <h2 id="section-title">Post</h2>
                        <p id="section-sub"></p>
                    </div>
                    <div class="post-creation-panel">"""

H3 = r"""<h3 id="panel-heading">+ Create Global Broadcast Post</h3>
                        <label for="new-post-category" style="display:block; color: var(--text-muted); font-size: 11px; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 6px;">Publish to</label>
                        <select id="new-post-category" onchange="setSection(this.value)">
                            <option value="live">Live Program</option>
                            <option value="news">Adventist News</option>
                            <option value="post">Post</option>
                        </select>"""

JS = r"""// ---- Dashboard sections: Live Program / Adventist News / Post ----
        const SECTIONS = {
            live: { name: 'Live Program', sub: 'Live videos only. Add a Facebook or YouTube live link to publish here.', heading: '+ Add Live Program', hint: 'Paste the Facebook Live or YouTube Live link here (required)...', empty: 'No live programs yet. Add a live link above.' },
            news: { name: 'Adventist News', sub: 'Church news, kept separate from announcements.', heading: '+ Add Adventist News', hint: 'Write the news story here, or paste a link (optional)...', empty: 'No Adventist News yet. Publish the first story above.' },
            post: { name: 'Post', sub: 'Announcements and general updates.', heading: '+ Create Global Broadcast Post', hint: 'Paste Facebook Live or YouTube Live link here (optional)...', empty: 'No active online announcements. Publish one above!' }
        };
        let currentSection = 'post';
        let allPosts = [];
        // Older posts have no category, so they count as Post.
        const catOf = p => (p && ['live', 'news', 'post'].includes(p.category)) ? p.category : 'post';

        function initSections() {
            const fromHash = location.hash.replace('#', '');
            if (SECTIONS[fromHash]) currentSection = fromHash;
            document.getElementById('sectionNav').addEventListener('click', e => {
                const b = e.target.closest('[data-section]');
                if (!b) return;
                setSection(b.dataset.section);
                if (document.getElementById('siteSidebar').classList.contains('open')) toggleSiteSidebar();
            });
            window.addEventListener('hashchange', () => {
                const h = location.hash.replace('#', '');
                if (SECTIONS[h] && h !== currentSection) setSection(h);
            });
            applySection();
        }

        function setSection(name) {
            if (!SECTIONS[name]) return;
            currentSection = name;
            history.replaceState(null, '', '#' + name);
            applySection();
            renderPosts(allPosts);
        }

        function applySection() {
            const s = SECTIONS[currentSection];
            document.querySelectorAll('#sectionNav [data-section]').forEach(b => b.classList.toggle('active', b.dataset.section === currentSection));
            document.getElementById('section-title').innerText = s.name;
            document.getElementById('section-sub').innerText = s.sub;
            document.getElementById('panel-heading').innerText = s.heading;
            document.getElementById('new-post-content').placeholder = s.hint;
            document.getElementById('new-post-category').value = currentSection;
            // Live Program takes a live link only, so hide the picture and video uploads there.
            const d = currentSection === 'live' ? 'none' : '';
            ['new-post-image', 'new-post-video'].forEach(id => {
                const el = document.getElementById(id);
                el.style.display = d;
                if (el.previousElementSibling) el.previousElementSibling.style.display = d;
            });
        }

        function updateSectionCounts(posts) {
            const c = { live: 0, news: 0, post: 0 };
            (posts || []).forEach(p => c[catOf(p)]++);
            Object.keys(c).forEach(k => {
                const el = document.getElementById('count-' + k);
                if (el) el.innerText = c[k];
            });
        }

        function moveOptions(cur) {
            return Object.keys(SECTIONS).map(k => `<option value="${k}" ${k === cur ? 'selected' : ''}>${SECTIONS[k].name}</option>`).join('');
        }

        async function movePost(id, target) {
            try {
                const posts = await getPostsFromCloud();
                const p = posts.find(x => x.id === id);
                if (!p) return;
                if (target === 'live' && !/https?:\/\/\S+/.test((p.content || '') + ' ' + (p.title || ''))) {
                    alert('Live Program posts need a YouTube or Facebook live link.');
                    lastRenderedPostsHash = '';
                    renderPosts(allPosts);
                    return;
                }
                p.category = target;
                await savePostsToCloud(posts);
                fetchOnlinePosts();
            } catch (err) {
                alert('Could not move the post: ' + err.message);
            }
        }

        function toggleSiteSidebar() {"""

DELETE_OLD = """<button class="delete-post-btn" onclick="deletePost('${post.id}')">Delete</button>"""
DELETE_NEW = """<span class="post-actions">
                            <select class="move-select" aria-label="Move to section" onchange="movePost('${post.id}', this.value)">${moveOptions(catOf(post))}</select>
                            <button class="delete-post-btn" onclick="deletePost('${post.id}')">Delete</button>
                        </span>"""

LIVE_CHECK = """if (currentSection === 'live' && !/https?:\\/\\/\\S+/.test(content)) {
                alert('Live Program posts need a YouTube or Facebook live link.');
                return;
            }
            publishBtn.disabled = true;"""

POST_FILTER = """const container = document.getElementById('posts-container');
            updateSectionCounts(posts);
            posts = (posts || []).filter(p => catOf(p) === currentSection);"""

VIDEO_LINE_OLD = 'const videoEmbedHtml = parseAndEmbedVideo((post.content || "") + " " + (post.title || ""));'
VIDEO_LINE_NEW = ("const isLive = currentSection === 'live';\n"
                  "                const videoEmbedHtml = parseAndEmbedVideo((post.content || \"\") + \" \" + (post.title || \"\"), isLive);")

# (old text, new text). Each old text must appear exactly once in index.html.
EDITS = [
    ("<!-- scmm-theme:end -->", "<!-- scmm-theme:end -->" + CSS),
    ('<a href="/index.html" data-page="dashboard">Dashboard</a>',
     '<a href="/index.html" data-page="dashboard">Dashboard</a>' + NAV),
    ('<div class="post-creation-panel">', HEAD),
    ("<h3>+ Create Global Broadcast Post</h3>", H3),
    ("initializeChronologicalTimeEngine();", "initSections();\n            initializeChronologicalTimeEngine();"),
    ("function toggleSiteSidebar() {", JS),
    ("renderPosts(posts);", "allPosts = posts;\n                renderPosts(posts);"),
    ("const imageFile = imageInput.files[0];", "const imageFile = currentSection === 'live' ? null : imageInput.files[0];"),
    ("const videoFile = videoInput.files[0];", "const videoFile = currentSection === 'live' ? null : videoInput.files[0];"),
    ("publishBtn.disabled = true;", LIVE_CHECK),
    ("id: Date.now().toString(),", "id: Date.now().toString(),\n                    category: currentSection,"),
    ("const container = document.getElementById('posts-container');", POST_FILTER),
    ("No active online announcements. Publish one above!", "${SECTIONS[currentSection].empty}"),
    ("const currentHash = JSON.stringify(posts);", "const currentHash = currentSection + JSON.stringify(posts);"),
    (VIDEO_LINE_OLD, VIDEO_LINE_NEW),
    ("if (post.imageUrl) {", "if (post.imageUrl && !isLive) {"),
    ("if (post.videoUrl) {", "if (post.videoUrl && !isLive) {"),
    ("${esc(post.content)}", "${isLive ? '' : esc(post.content)}"),
    (DELETE_OLD, DELETE_NEW),
    ("function parseAndEmbedVideo(text) {", "function parseAndEmbedVideo(text, videoOnly) {"),
    ("if (directUrl) {", "if (directUrl && !(videoOnly && mediaHtml)) {"),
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
        print("    (this copy differs from the one I was given; nothing was changed)")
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
    print("Adding dashboard sections...")
    ok = all([patch(p) for p in files])
    print("Done." if ok else "Finished with problems, see above.")