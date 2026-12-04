"""Adds thumbnails to posting on the dashboard (index.html).
Run in the folder with index.html:  python patch_thumbnails.py
Backup: index.thumbs-backup.html (made once). Stops without changing anything if the file differs."""
import shutil, sys, pathlib

p = pathlib.Path('index.html')
if not p.exists():
    sys.exit('index.html not found. Run this in the folder that contains it.')
s = p.read_text(encoding='utf-8')
if 'new-post-thumb' in s:
    sys.exit('index.html already has the thumbnail feature.')

FORM = r"""

                        <label for="new-post-thumb" style="display:block; color: var(--text-muted); font-size: 11px; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 6px;">Thumbnail (optional)</label>
                        <input type="file" id="new-post-thumb" accept="image/*" style="margin-bottom: 8px;" onchange="previewThumb()">
                        <div id="thumb-preview" class="thumb-preview" style="display:none;"><img alt="Thumbnail preview"><button type="button" onclick="clearThumb()">Remove</button></div>
                        <div class="thumb-hint">Shown as the cover of the post or video. Best size: 16:9 (for example 1280 x 720). If you skip it, YouTube links and uploaded videos get one automatically.</div>"""

HELPERS = r"""// ---- Thumbnails ----
        async function uploadThumb(file) {
            if (!/^image\//.test(file.type)) throw new Error('Thumbnail must be an image file.');
            if (file.size > 8 * 1024 * 1024) throw new Error('Thumbnail must be under 8 MB.');
            const url = await uploadToCloudinary(file, 'image');
            return url.replace('/image/upload/', '/image/upload/c_fill,g_auto,w_800,h_450,q_auto,f_auto/');
        }
        function videoThumb(videoUrl) {
            if (!/^https:\/\/res\.cloudinary\.com\//.test(videoUrl || '')) return '';
            return videoUrl.replace('/video/upload/', '/video/upload/so_0,c_fill,w_800,h_450,q_auto/').replace(/\.[A-Za-z0-9]+$/, '.jpg');
        }
        function ownThumb(post) {
            const t = post && post.thumbnailUrl;
            return (t && /^https:\/\/res\.cloudinary\.com\//.test(t)) ? t : '';
        }
        function thumbFor(post) {
            return ownThumb(post) || videoThumb(post && post.videoUrl);
        }
        function previewThumb() {
            const input = document.getElementById('new-post-thumb');
            const box = document.getElementById('thumb-preview');
            const f = input.files[0];
            if (!f) { box.style.display = 'none'; return; }
            box.querySelector('img').src = URL.createObjectURL(f);
            box.style.display = 'flex';
        }
        function clearThumb() {
            const input = document.getElementById('new-post-thumb');
            if (input) input.value = '';
            const box = document.getElementById('thumb-preview');
            if (box) box.style.display = 'none';
        }
        function changeThumb(id) {
            const input = document.createElement('input');
            input.type = 'file';
            input.accept = 'image/*';
            input.onchange = async () => {
                const f = input.files[0];
                if (!f) return;
                try {
                    const url = await uploadThumb(f);
                    const posts = await getPostsFromCloud();
                    const p = posts.find(x => x.id === id);
                    if (!p) return;
                    p.thumbnailUrl = url;
                    await savePostsToCloud(posts);
                    lastRenderedPostsHash = '';
                    fetchOnlinePosts();
                } catch (e) {
                    alert('Could not update the thumbnail: ' + e.message);
                }
            };
            input.click();
        }

        """

UPLOAD = r"""let thumbnailUrl = '';
                if (thumbFile) {
                    progressEl.innerText = 'Uploading thumbnail...';
                    thumbnailUrl = await uploadThumb(thumbFile);
                }

                """

THUMB_ONLY = r"""let thumbOnlyHtml = '';
                if (!videoEmbedHtml && !uploadedVideoHtml && ownThumb(post) && !(post.imageUrl && !isLive)) {
                    thumbOnlyHtml = `<img src="${esc(ownThumb(post))}" style="width:100%; border-radius:8px; margin-top:12px; display:block; aspect-ratio:16/9; object-fit:cover;" alt="Thumbnail">`;
                }

                """

CSS = r"""<!-- scmm-thumbs:start -->
<style>
.thumb-preview{display:none;align-items:center;gap:10px;margin-bottom:8px}
.thumb-preview img{width:160px;aspect-ratio:16/9;object-fit:cover;border-radius:8px;border:1px solid var(--line)}
.post-creation-panel .thumb-preview button{width:auto;background:#e8dfc6;color:#1d2f2a;border:0;border-radius:6px;padding:6px 12px;font-size:11px;font-weight:bold;text-transform:uppercase;cursor:pointer;letter-spacing:0}
.thumb-hint{font-size:11.5px;color:#6b6a55;margin-bottom:12px;line-height:1.4}
.thumb-btn{background:#fff8ea;color:#0b5d4b;border:1px solid var(--line);border-radius:4px;padding:6px 10px;font-size:11px;font-weight:bold;text-transform:uppercase;cursor:pointer}
.thumb-btn:hover{background:#eef6f2}
</style>
<!-- scmm-thumbs:end -->
"""

edits = [
    ('<input type="file" id="new-post-video" accept="video/*" style="margin-bottom: 12px;">',
     '<input type="file" id="new-post-video" accept="video/*" style="margin-bottom: 12px;">' + FORM),
    ("const videoFile = currentSection === 'live' ? null : videoInput.files[0];",
     "const videoFile = currentSection === 'live' ? null : videoInput.files[0];\n            const thumbFile = document.getElementById('new-post-thumb').files[0];"),
    ("progressEl.innerText = 'Saving post...';", UPLOAD + "progressEl.innerText = 'Saving post...';"),
    ("videoUrl: videoUrl,", "videoUrl: videoUrl,\n                    thumbnailUrl: thumbnailUrl,"),
    ("videoInput.value = '';", "videoInput.value = '';\n                clearThumb();"),
    ("function esc(s) {", HELPERS + "function esc(s) {"),
    ("function parseAndEmbedVideo(text, videoOnly) {", "function parseAndEmbedVideo(text, videoOnly, customThumb) {"),
    ("'', 'Facebook video - click to play'", "customThumb || '', 'Facebook video - click to play'"),
    ("`https://i.ytimg.com/vi/${ytId}/hqdefault.jpg`, 'YouTube video - click to play'",
     "customThumb || `https://i.ytimg.com/vi/${ytId}/hqdefault.jpg`, 'YouTube video - click to play'"),
    ('const videoEmbedHtml = parseAndEmbedVideo((post.content || "") + " " + (post.title || ""), isLive);',
     'const videoEmbedHtml = parseAndEmbedVideo((post.content || "") + " " + (post.title || ""), isLive, ownThumb(post));'),
    ('<video controls preload="none" playsinline style=',
     '<video controls preload="none" playsinline poster="${esc(thumbFor(post))}" style='),
    ("card.innerHTML = `", THUMB_ONLY + "card.innerHTML = `"),
    ("${uploadedImageHtml}", "${thumbOnlyHtml}\n                    ${uploadedImageHtml}"),
    ("<button class=\"delete-post-btn\" onclick=\"deletePost('${post.id}')\">Delete</button>",
     "<button class=\"thumb-btn\" onclick=\"changeThumb('${post.id}')\">Thumbnail</button>\n                            <button class=\"delete-post-btn\" onclick=\"deletePost('${post.id}')\">Delete</button>"),
    ("</head>", CSS + "</head>"),
]

for old, new in edits:
    n = s.count(old)
    if n != 1:
        sys.exit('Not patched (your index.html differs from the one I saw). Could not find exactly one match for:\n  ' + old[:70])
    s = s.replace(old, new, 1)

shutil.copy(p, 'index.thumbs-backup.html')
p.write_text(s, encoding='utf-8')
print('Done. Thumbnail upload added. Backup: index.thumbs-backup.html')