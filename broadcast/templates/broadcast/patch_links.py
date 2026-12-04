"""Accept any Facebook video link (share, watch, reel, live, m./web. links, fb.watch, links without https://)
and more YouTube link types, on the dashboard (index.html) and the public page (viewer.html).
Run in the folder with both files:  python patch_links.py
Backups: *.links-backup.html (made once). A file that differs from expected is left unchanged."""
import shutil, sys, pathlib

COMMON = [
    (r"""const fbRegex = /(https?:\/\/(?:www\.)?(?:facebook\.com|fb\.watch|[\w.-]+\/videos\/|[\w.-]+\/live_videos\/)[^\s]+)/g;""",
     r"""const fbRegex = /(?:https?:\/\/)?(?:[\w-]+\.)*(?:facebook\.com|fb\.watch|fb\.com|fb\.me)\/[^\s]+|https?:\/\/[\w.-]+\/(?:videos|live_videos)\/[^\s]+/gi;"""),
    (r"""const cleanUrl = encodeURIComponent(rawUrl);""",
     r"""const cleanUrl = encodeURIComponent((/^https?:\/\//i.test(rawUrl) ? rawUrl : 'https://' + rawUrl).replace(/^(https?:\/\/)(?:m|web|mbasic|touch|mobile)\.facebook\.com/i, '$1www.facebook.com'));"""),
    (r"""const directUrl = match ? match[0].replace(/[.,;!?)]$/, '') : '';""",
     r"""const looseUrl = text.match(/(?:www\.)?(?:[\w-]+\.)+[a-z]{2,}\/[^\s]*/i);
            const directUrl = match ? match[0].replace(/[.,;!?)]$/, '') : (looseUrl ? 'https://' + looseUrl[0].replace(/[.,;!?)]$/, '') : '');"""),
    (r"""if (directUrl && !(videoOnly && mediaHtml)) {""",
     r"""if (directUrl && !(videoOnly && mediaHtml && !fbMatch)) {"""),
    (r"""/facebook|fb\.watch/.test(directUrl)""",
     r"""/facebook|fb\.watch|fb\.com|fb\.me/.test(directUrl)"""),
    (r"""const ytRegex = /(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:watch\?v=|live\/|embed\/)|youtu\.be\/)([a-zA-Z0-9_-]{11})/g;""",
     r"""const ytRegex = /(?:https?:\/\/)?(?:www\.|m\.|music\.)?(?:youtube\.com\/(?:watch\?(?:[^\s#]*&)?v=|live\/|embed\/|shorts\/|v\/)|youtu\.be\/)([a-zA-Z0-9_-]{11})/g;"""),
    (r"""/^https?:\/\/\S+$/.test((post.content || '').trim())""",
     r"""/^(?:https?:\/\/)?[\w.-]+\.[a-z]{2,}\/\S*$/i.test((post.content || '').trim())"""),
]

INDEX_ONLY = [
    (r"""!/https?:\/\/\S+/.test((p.content || '') + ' ' + (p.title || ''))""",
     r"""!hasLink((p.content || '') + ' ' + (p.title || ''))""", True),
    (r"""!/https?:\/\/\S+/.test(content)""", r"""!hasLink(content)""", True),
    (r"""function esc(s) {""",
     r"""function hasLink(t) {
            return /(?:https?:\/\/|www\.)\S+|(?:[\w-]+\.)+[a-z]{2,}\/\S*/i.test(t || '');
        }

        function esc(s) {""", True),
    (r"""hint: 'Paste the Facebook Live or YouTube Live link here (required)...'""",
     r"""hint: 'Paste any Facebook or YouTube link to the live or recorded video here (required)...'""", False),
]

def patch(name, extra):
    p = pathlib.Path(name)
    if not p.exists():
        print('Skipped (not in this folder):', name)
        return
    s = p.read_text(encoding='utf-8')
    if 'fb.watch|fb.com|fb.me' in s or r'fb\.watch|fb\.com|fb\.me)' in s:
        print('Already patched:', name)
        return
    todo = [(o, n, True) for o, n in COMMON] + extra
    for old, new, required in todo:
        c = s.count(old)
        if c == 1:
            s = s.replace(old, new, 1)
        elif required:
            print('NOT patched (%s differs from the one I saw). No exact match for:\n   %s' % (name, old[:70]))
            return
        else:
            print('  note: optional change skipped in', name)
    bak = pathlib.Path(name.replace('.html', '.links-backup.html'))
    if not bak.exists():
        shutil.copy(p, bak)
    p.write_text(s, encoding='utf-8')
    print('Patched:', name)

patch('index.html', INDEX_ONLY)
patch('viewer.html', [])
print('Done.')