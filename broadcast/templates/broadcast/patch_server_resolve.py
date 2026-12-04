"""Adds (or upgrades) /api/resolve in server.js so Facebook /share/ links, fb.watch and mobile links
are turned into the real video address, which is what lets the video play on the website.
Run in the folder with server.js (broadcast\\templates):  python patch_server_resolve.py
Safe to run again; it replaces an older version of the same feature. Backup: server.resolve-backup.js (once)."""
import re, shutil, sys, pathlib

p = pathlib.Path('server.js')
if not p.exists():
    sys.exit('server.js not found. Run this in the folder that contains server.js.')
s = p.read_text(encoding='utf-8')
ANCHOR = '// Route handlers'
START, END = '// ---- scmm-resolve:start ----', '// ---- scmm-resolve:end ----'
if s.count(ANCHOR) != 1:
    sys.exit('Not patched: could not find the line "// Route handlers" in server.js exactly once.')

ROUTE = r"""// ---- scmm-resolve:start ----
// Turns Facebook share/short links into the real video address so the player can show them.
const fbResolveCache = new Map();
const FB_AGENTS = [
    'facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
];
function fbMeta(html, name) {
    const a = html.match(new RegExp('<meta[^>]+property=["\']og:' + name + '["\'][^>]+content=["\']([^"\']+)["\']', 'i'));
    const b = html.match(new RegExp('<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:' + name + '["\']', 'i'));
    const m = a || b;
    return m ? m[1].replace(/&amp;/g, '&') : '';
}
function fbFindVideoId(html) {
    const pats = [/"video_id":"?(\d{8,})/, /"videoId":"?(\d{8,})/, /facebook\.com\/(?:watch\/\?v=|reel\/|[^"'\s\/]+\/videos\/)(\d{8,})/, /fb:\/\/(?:video|reel)\/?\??(?:id=)?(\d{8,})/];
    for (const pat of pats) {
        const m = html.match(pat);
        if (m) return m[1];
    }
    return '';
}
app.get('/api/resolve', async (req, res) => {
    try {
        let raw = String(req.query.url || '').trim();
        if (!/^https?:\/\//i.test(raw)) raw = 'https://' + raw;
        let u = new URL(raw);
        if (/(^|\.)l\.facebook\.com$/i.test(u.hostname) && u.searchParams.get('u')) u = new URL(u.searchParams.get('u'));
        if (!/(^|\.)(facebook\.com|fb\.watch|fb\.com|fb\.me)$/i.test(u.hostname)) return res.status(400).json({ ok: false });
        const hit = fbResolveCache.get(u.href);
        if (hit && Date.now() - hit.t < hit.ttl) return res.json(hit.v);
        let result = null;
        for (const agent of FB_AGENTS) {
            try {
                const ctrl = new AbortController();
                const timer = setTimeout(() => ctrl.abort(), 7000);
                const r = await fetch(u.href, {
                    redirect: 'follow',
                    signal: ctrl.signal,
                    headers: { 'User-Agent': agent, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9' }
                });
                clearTimeout(timer);
                const html = (await r.text()).slice(0, 600000);
                let final = r.url || u.href;
                const ogUrl = fbMeta(html, 'url');
                if (ogUrl && /facebook\.com/i.test(ogUrl)) final = ogUrl;
                if (/\/login|checkpoint/i.test(final)) final = '';
                const good = final && !/\/share\//i.test(final) && /\/(?:reel|reels|watch|videos|video\.php|permalink\.php|posts)\b|[?&]v=\d/i.test(final);
                const id = good ? '' : fbFindVideoId(html);
                if (good) result = { ok: true, url: final };
                else if (id) result = { ok: true, url: 'https://www.facebook.com/watch/?v=' + id };
                if (result) {
                    result.image = fbMeta(html, 'image');
                    result.title = fbMeta(html, 'title');
                    break;
                }
            } catch (e) { /* try the next user agent */ }
        }
        const out = result || { ok: false };
        fbResolveCache.set(u.href, { t: Date.now(), ttl: out.ok ? 3600000 : 300000, v: out });
        if (fbResolveCache.size > 500) fbResolveCache.delete(fbResolveCache.keys().next().value);
        res.json(out);
    } catch (e) {
        res.json({ ok: false });
    }
});
// ---- scmm-resolve:end ----

"""

bak = pathlib.Path('server.resolve-backup.js')
if not bak.exists():
    shutil.copy(p, bak)
# remove any earlier version of this feature
s = re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\n*', '', s, flags=re.S)
old = s.find('// Resolve Facebook share/short links to their real video address')
if old != -1 and s.find(ANCHOR) > old:
    s = s[:old] + s[s.find(ANCHOR):]
s = s.replace(ANCHOR, ROUTE + ANCHOR, 1)
p.write_text(s, encoding='utf-8')
print('Done. /api/resolve added or upgraded in server.js.')