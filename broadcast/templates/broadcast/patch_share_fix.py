"""Makes Facebook /share/ links work on the website, automatically.
 Dashboard (index.html): when you post a share link, the real video address is looked up and saved with the post;
   if it cannot be found you are warned right away. A button fixes the older posts too.
 Both pages: every Facebook video gets a visible "Watch on Facebook" button, so viewers can always open it.
Run in the folder with index.html and viewer.html:  python patch_share_fix.py
Run patch_links.py, patch_reels.py and patch_more_links.py first. Backups: *.sharefix-backup.html (made once)."""
import shutil, sys, pathlib

CSS = r"""<!-- scmm-sharefix:start -->
<style>
.fb-open{position:absolute;right:12px;bottom:12px;z-index:2;background:rgba(0,0,0,.68);color:#fff!important;border-radius:999px;padding:8px 14px;font-size:12px;font-weight:700;text-decoration:none;letter-spacing:.3px}
.fb-open:hover,.fb-open:focus-visible{background:#1877f2}
.post-creation-panel .fix-links-btn{background:#fff8ea;color:#0b5d4b;border:1px solid var(--line);margin-top:10px}
</style>
<!-- scmm-sharefix:end -->
</head>"""

FB_PATTERN = r"""/(?:https?:\/\/)?(?:[\w-]+\.)*(?:facebook\.com\/share\/|fb\.watch\/|fb\.me\/|l\.facebook\.com\/)[^\s]+/i"""

CHECK = r"""let fbUrl = '';
                const fbShare = content.match(""" + FB_PATTERN + r""");
                if (fbShare) {
                    progressEl.innerText = 'Checking the Facebook link...';
                    try {
                        const rr = await fetch('/api/resolve?url=' + encodeURIComponent(fbShare[0].replace(/[.,;!?)]$/, '')));
                        const dd = await rr.json();
                        if (dd && dd.ok && dd.url) fbUrl = dd.url;
                    } catch (e) { console.error('Resolve failed:', e); }
                    if (!fbUrl && !confirm('This Facebook share link could not be converted automatically, so it may show Video Unavailable on the website.\n\nTip: open the video on Facebook, copy the address from the browser bar (it contains /reel/ or /watch/?v=), and paste that instead.\n\nPost it anyway?')) {
                        return;
                    }
                }

                progressEl.innerText = 'Saving post...';"""

FIXFN = r"""// ---- Fix Facebook share links on older posts ----
        async function fixOldFacebookPosts() {
            const btn = document.getElementById('fixLinksBtn');
            const label = btn.innerText;
            btn.disabled = true;
            btn.innerText = 'Checking posts...';
            let fixed = 0;
            const failed = [];
            try {
                const posts = await getPostsFromCloud();
                for (const p of posts) {
                    if (p.fbUrl) continue;
                    const m = ((p.content || '') + ' ' + (p.title || '')).match(""" + FB_PATTERN + r""");
                    if (!m) continue;
                    try {
                        const r = await fetch('/api/resolve?url=' + encodeURIComponent(m[0].replace(/[.,;!?)]$/, '')));
                        const d = await r.json();
                        if (d && d.ok && d.url) { p.fbUrl = d.url; fixed++; } else { failed.push(p.title || 'Untitled post'); }
                    } catch (e) { failed.push(p.title || 'Untitled post'); }
                }
                if (fixed) {
                    await savePostsToCloud(posts);
                    lastRenderedPostsHash = '';
                    fetchOnlinePosts();
                }
                alert(fixed + ' post(s) fixed.' + (failed.length ? '\n\nCould not be converted automatically:\n- ' + failed.join('\n- ') + '\n\nFor these, open the video on Facebook, copy the address from the browser bar, and post it again.' : ''));
            } catch (e) {
                alert('Could not check the posts: ' + e.message);
            } finally {
                btn.disabled = false;
                btn.innerText = label;
            }
        }

        // ---- Resolve Facebook share/short links, and other video sites ----"""

COMMON = [
    (r"""<span class="facade-label">${label}</span>""",
     r"""<span class="facade-label">${label}</span>
                    ${fb ? `<a class="fb-open" href="${esc(fb)}" target="_blank" rel="noopener" onclick="event.stopPropagation()">Watch on Facebook &#8599;</a>` : ''}"""),
    (r"""needsResolve(rawUrl) ? rawUrl : ''""", r"""rawUrl"""),
    (r"""if (!raw || el.dataset.resolved) continue;""", r"""if (!raw || el.dataset.resolved || !needsResolve(raw)) continue;"""),
    (r"""const videoEmbedHtml = parseAndEmbedVideo((post.content || "") + " " + (post.title || ""), isLive""",
     r"""const videoEmbedHtml = parseAndEmbedVideo((post.fbUrl ? post.fbUrl + ' ' : '') + (post.content || "") + " " + (post.title || ""), isLive"""),
    (r"""</head>""", CSS),
]

INDEX_ONLY = [
    (r"""progressEl.innerText = 'Saving post...';""", CHECK),
    (r"""videoUrl: videoUrl,""", r"""videoUrl: videoUrl,
                    fbUrl: fbUrl,"""),
    (r"""<button id="publishBtn" onclick="publishOnlinePost()">Publish Live Online</button>""",
     r"""<button id="publishBtn" onclick="publishOnlinePost()">Publish Live Online</button>
                        <button type="button" id="fixLinksBtn" class="fix-links-btn" onclick="fixOldFacebookPosts()">Fix Facebook links on older posts</button>"""),
    (r"""// ---- Resolve Facebook share/short links, and other video sites ----""", FIXFN),
]

def patch(name, extra):
    p = pathlib.Path(name)
    if not p.exists():
        print('Skipped (not in this folder):', name)
        return
    s = p.read_text(encoding='utf-8')
    if 'fb-open' in s:
        print('Already patched:', name)
        return
    if 'resolveFacebookLinks' not in s:
        print('NOT patched (%s): run patch_links.py, patch_reels.py and patch_more_links.py first.' % name)
        return
    for old, new in COMMON + extra:
        if s.count(old) != 1:
            print('NOT patched (%s differs from the one I saw). No exact match for:\n   %s' % (name, old[:70]))
            return
        s = s.replace(old, new, 1)
    bak = pathlib.Path(name.replace('.html', '.sharefix-backup.html'))
    if not bak.exists():
        shutil.copy(p, bak)
    p.write_text(s, encoding='utf-8')
    print('Patched:', name)

patch('index.html', INDEX_ONLY)
patch('viewer.html', [])
print('Done.')