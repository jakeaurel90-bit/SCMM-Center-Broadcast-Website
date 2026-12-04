"""Makes more links viewable on the site (dashboard index.html and public viewer.html):
 - Facebook share links, fb.watch and other short or mobile links are resolved by the server to the real video
 - Vimeo, Dailymotion, TikTok, Instagram, Google Drive video links and direct video files (.mp4 etc.) play on the page
Run in the folder with both files:  python patch_more_links.py
Run patch_links.py and patch_reels.py first. Backups: *.morelinks-backup.html (made once)."""
import shutil, sys, pathlib

HELPERS = r"""// ---- Resolve Facebook share/short links, and other video sites ----
        const fbResolved = {};
        function needsResolve(u) {
            return /facebook\.com\/share\/|fb\.watch|fb\.me|fb\.com|l\.facebook\.com|\/\/(?:m|web|mbasic|touch|mobile)\.facebook\.com/i.test(u || '');
        }
        async function resolveFacebookLinks() {
            const els = document.querySelectorAll('.video-facade[data-fb]');
            for (const el of els) {
                const raw = el.dataset.fb;
                if (!raw || el.dataset.resolved) continue;
                el.dataset.resolved = '1';
                try {
                    let d = fbResolved[raw];
                    if (!d) {
                        const r = await fetch('/api/resolve?url=' + encodeURIComponent(raw));
                        d = await r.json();
                        fbResolved[raw] = d;
                    }
                    if (!d || !d.ok || !d.url) continue;
                    const isReel = /\/reels?\//i.test(d.url);
                    el.dataset.src = 'https://www.facebook.com/plugins/video.php?href=' + encodeURIComponent(d.url) + '&show_text=false' + (isReel ? '&width=360&height=640' : '&width=560') + '&autoplay=true';
                    if (isReel) el.classList.add('reel');
                    if (d.image && !el.querySelector('img') && /^https:\/\/[\w.-]*(?:fbcdn\.net|facebook\.com)\//.test(d.image)) {
                        const img = document.createElement('img');
                        img.src = d.image;
                        img.alt = '';
                        img.loading = 'lazy';
                        el.insertBefore(img, el.firstChild);
                    }
                } catch (e) { /* keep the original link */ }
            }
        }
        function otherEmbed(text) {
            let m;
            if ((m = /vimeo\.com\/(?:video\/|channels\/[\w-]+\/|groups\/[\w-]+\/videos\/)?(\d{6,})/i.exec(text))) return { src: 'https://player.vimeo.com/video/' + m[1] + '?autoplay=1', label: 'Vimeo video - click to play' };
            if ((m = /dailymotion\.com\/video\/([a-z0-9]+)|dai\.ly\/([a-z0-9]+)/i.exec(text))) return { src: 'https://www.dailymotion.com/embed/video/' + (m[1] || m[2]) + '?autoplay=1', label: 'Dailymotion video - click to play' };
            if ((m = /tiktok\.com\/@[\w.-]+\/video\/(\d+)/i.exec(text))) return { src: 'https://www.tiktok.com/embed/v2/' + m[1], label: 'TikTok video - click to play', cls: 'reel' };
            if ((m = /instagram\.com\/(?:[\w.-]+\/)?(reel|reels|p|tv)\/([\w-]+)/i.exec(text))) return { src: 'https://www.instagram.com/' + (/^reel/i.test(m[1]) ? 'reel' : 'p') + '/' + m[2] + '/embed', label: 'Instagram - click to play', cls: 'reel' };
            if ((m = /drive\.google\.com\/file\/d\/([\w-]+)/i.exec(text))) return { src: 'https://drive.google.com/file/d/' + m[1] + '/preview', label: 'Google Drive video - click to play' };
            if ((m = /https?:\/\/[^\s]+?\.(?:mp4|webm|ogg|mov|m4v)(?:\?[^\s]*)?/i.exec(text))) return { file: m[0].replace(/[.,;!?)]$/, '') };
            return null;
        }
        // Shows a thumbnail + play button. The real player loads only after a click.
        function videoFacade(embedSrc, thumb, label, cls, fb) {
            if (fb) setTimeout(resolveFacebookLinks, 0);"""

OTHER = r"""if (!mediaHtml) {
                const o = otherEmbed(text);
                if (o) {
                    mediaHtml = o.file
                        ? '<video controls preload="none" playsinline src="' + esc(o.file) + '" style="width:100%; border-radius:8px; margin-top:12px; display:block; background:#000;"></video>'
                        : videoFacade(o.src, '', o.label, o.cls || '');
                }
            }

            if (directUrl && !(videoOnly && mediaHtml && !fbMatch)) {"""

EDITS = [
    (r"""function videoFacade(embedSrc, thumb, label, cls) {""", HELPERS),
    (r'''data-src="${embedSrc}"''',
     r'''data-src="${embedSrc}" data-fb="${fb ? esc(fb) : ''}"'''),
    (r"""'Facebook video - click to play', isReel ? 'reel' : '');""",
     r"""'Facebook video - click to play', isReel ? 'reel' : '', needsResolve(rawUrl) ? rawUrl : '');"""),
    (r"""if (directUrl && !(videoOnly && mediaHtml && !fbMatch)) {""", OTHER),
]

def patch(name):
    p = pathlib.Path(name)
    if not p.exists():
        print('Skipped (not in this folder):', name)
        return
    s = p.read_text(encoding='utf-8')
    if 'resolveFacebookLinks' in s:
        print('Already patched:', name)
        return
    if 'isReel' not in s or 'fb\\.watch|fb\\.com|fb\\.me' not in s:
        print('NOT patched (%s): run patch_links.py and patch_reels.py first.' % name)
        return
    for old, new in EDITS:
        if s.count(old) != 1:
            print('NOT patched (%s differs from the one I saw). No exact match for:\n   %s' % (name, old[:70]))
            return
        s = s.replace(old, new, 1)
    bak = pathlib.Path(name.replace('.html', '.morelinks-backup.html'))
    if not bak.exists():
        shutil.copy(p, bak)
    p.write_text(s, encoding='utf-8')
    print('Patched:', name)

patch('index.html')
patch('viewer.html')
print('Done.')
