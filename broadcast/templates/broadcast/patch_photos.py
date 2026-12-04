"""Admin tools for administrators.html: photo upload, edit names/titles, and a Staff section (14 cards).
Run in the folder with administrators.html:  python patch_photos.py
Safe to run again. Backup: administrators.photos-backup.html (made once)."""
import re, shutil, sys, pathlib

p = pathlib.Path('administrators.html')
if not p.exists():
    sys.exit('administrators.html not found. Run this in the folder that contains it.')
s = p.read_text(encoding='utf-8')
if '</body>' not in s or '<div class="placeholder-note">' not in s:
    sys.exit('Not patched: administrators.html differs from the expected page.')

bak = pathlib.Path('administrators.photos-backup.html')
if not bak.exists():
    shutil.copy(p, bak)

BLOCK = r"""<!-- scmm-photos:start -->
<style>
.roster-grid { grid-template-columns: repeat(auto-fill, minmax(min(100%, 280px), 1fr)); }
.roster-avatar { width: 100%; max-width: 260px; height: auto; aspect-ratio: 1 / 1; border-radius: 10px; font-size: 56px; margin: 0 auto 14px; }
.roster-avatar.has-photo { background-size: cover; background-position: center 15%; background-repeat: no-repeat; background-color: #e8dfc6; color: transparent; }
.staff-slot.is-empty { border-style: dashed; }
.staff-slot.is-empty .roster-title { font-style: italic; }
.card-actions { display: flex; gap: 6px; justify-content: center; flex-wrap: wrap; margin-top: 12px; }
.photo-upload-btn, .card-edit-btn { border-radius: 6px; padding: 7px 12px; font-size: 11px; font-weight: bold; text-transform: uppercase; letter-spacing: 0.4px; cursor: pointer; }
.photo-upload-btn { background: #e2b13c; color: #111; border: 0; }
.photo-upload-btn:hover { background: #f0c24f; }
.photo-upload-btn:disabled { background: #bbb; cursor: wait; }
.card-edit-btn { background: #fff; color: #0b5d4b; border: 1px solid #0b5d4b; }
.card-edit-btn:hover { background: #eef6f2; }
.edit-box { margin-top: 6px; }
.edit-box input, .edit-box textarea { width: 100%; padding: 8px 10px; margin-bottom: 6px; border: 1px solid #d8cba5; border-radius: 6px; font: inherit; font-size: 13px; background: #fff8ea; color: #1d2f2a; }
.edit-box textarea { resize: vertical; min-height: 54px; }
.edit-actions { display: flex; gap: 6px; justify-content: center; }
.edit-actions button { border: 0; border-radius: 5px; padding: 6px 12px; font-size: 11px; font-weight: bold; text-transform: uppercase; cursor: pointer; }
.edit-save { background: #0b5d4b; color: #fff; }
.edit-cancel { background: #e8dfc6; color: #1d2f2a; }
.content-card p { font-size: 16px; }
.roster-heading { font-size: 22px; }
.roster-name { font-size: 19px; line-height: 1.3; margin-bottom: 6px; }
.roster-title { font-size: 14px; line-height: 1.45; }
.photo-upload-btn, .card-edit-btn { font-size: 12px; padding: 8px 14px; }
.edit-box input, .edit-box textarea { font-size: 15px; }
.edit-actions button { font-size: 12px; }
</style>
<script>
(function () {
    var DB = "https://scmm-broadcast-default-rtdb.asia-southeast1.firebasedatabase.app";
    var CLOUD = "daluu6m1n", PRESET = "scmm_uploads";
    var isAdmin = sessionStorage.getItem('scmm_admin_logged') === 'true';

    function keyOf(name) {
        return name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    }
    function initials(name) {
        var w = name.replace(/[^A-Za-z\u00C0-\u024F ]/g, ' ').split(/\s+/).filter(Boolean);
        if (!w.length) return '?';
        return (w[0][0] + (w.length > 1 ? w[w.length - 1][0] : '')).toUpperCase();
    }
    function showPhoto(avatar, url) {
        if (!/^https:\/\/res\.cloudinary\.com\//.test(url)) return;
        var full = url.replace(/\/upload\/c_[^\/]+\//, '/upload/c_limit,w_800,h_1000,q_auto,f_auto/');
        avatar.style.backgroundImage = 'url("' + full + '")';
        avatar.classList.add('has-photo');
    }
    async function putJson(path, value) {
        var res = await fetch(DB + path + '.json', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(value)
        });
        if (!res.ok) throw new Error('Could not save (' + res.status + ')');
    }
    async function uploadPhoto(file) {
        var fd = new FormData();
        fd.append('file', file);
        fd.append('upload_preset', PRESET);
        var res = await fetch('https://api.cloudinary.com/v1_1/' + CLOUD + '/image/upload', { method: 'POST', body: fd });
        if (!res.ok) throw new Error('Upload failed (' + res.status + ')');
        var data = await res.json();
        return data.secure_url.replace('/upload/', '/upload/c_limit,w_800,h_1000,q_auto,f_auto/');
    }
    function makeBtn(cls, text) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = cls;
        b.textContent = text;
        return b;
    }
    function addPhotoButton(card, actions, hasPhoto) {
        var avatar = card.querySelector('.roster-avatar');
        var input = document.createElement('input');
        input.type = 'file';
        input.accept = 'image/*';
        input.style.display = 'none';
        var btn = makeBtn('photo-upload-btn', hasPhoto ? 'Change photo' : 'Upload photo');
        btn.addEventListener('click', function () { input.click(); });
        input.addEventListener('change', async function () {
            var file = input.files[0];
            if (!file) return;
            if (!/^image\//.test(file.type)) { alert('Please choose an image file.'); input.value = ''; return; }
            if (file.size > 8 * 1024 * 1024) { alert('Please choose a photo under 8 MB.'); input.value = ''; return; }
            btn.disabled = true;
            btn.textContent = 'Uploading...';
            try {
                var url = await uploadPhoto(file);
                await putJson('/adminPhotos/' + card.dataset.id, url);
                showPhoto(avatar, url);
                btn.textContent = 'Change photo';
            } catch (e) {
                alert('Photo upload failed: ' + e.message);
                btn.textContent = avatar.classList.contains('has-photo') ? 'Change photo' : 'Upload photo';
            } finally {
                btn.disabled = false;
                input.value = '';
            }
        });
        actions.appendChild(btn);
        actions.appendChild(input);
    }
    function addEditButton(card, actions) {
        var btn = makeBtn('card-edit-btn', 'Edit details');
        btn.addEventListener('click', function () { startEdit(card, actions); });
        actions.appendChild(btn);
    }
    function startEdit(card, actions) {
        var nameEl = card.querySelector('.roster-name');
        var titleEl = card.querySelector('.roster-title');
        var avatar = card.querySelector('.roster-avatar');
        var box = document.createElement('div');
        box.className = 'edit-box';
        var n = document.createElement('input');
        n.type = 'text'; n.maxLength = 80; n.placeholder = 'Full name'; n.value = card.classList.contains('is-empty') ? '' : nameEl.textContent.trim();
        var t = document.createElement('textarea');
        t.maxLength = 200; t.placeholder = 'Position / title'; t.value = card.classList.contains('is-empty') ? '' : titleEl.textContent.trim();
        var row = document.createElement('div');
        row.className = 'edit-actions';
        var save = makeBtn('edit-save', 'Save');
        var cancel = makeBtn('edit-cancel', 'Cancel');
        row.appendChild(save);
        row.appendChild(cancel);
        box.appendChild(n); box.appendChild(t); box.appendChild(row);
        nameEl.style.display = 'none';
        titleEl.style.display = 'none';
        actions.style.display = 'none';
        card.insertBefore(box, actions);
        function close() {
            box.remove();
            nameEl.style.display = '';
            titleEl.style.display = '';
            actions.style.display = '';
        }
        cancel.addEventListener('click', close);
        save.addEventListener('click', async function () {
            var name = n.value.trim(), title = t.value.trim();
            if (!name) { alert('Please enter a name.'); return; }
            save.disabled = true;
            save.textContent = 'Saving...';
            try {
                await putJson('/adminRoster/' + card.dataset.id, { name: name, title: title });
                nameEl.textContent = name;
                titleEl.textContent = title;
                if (!avatar.classList.contains('has-photo')) avatar.textContent = initials(name);
                card.classList.remove('is-empty');
                close();
            } catch (e) {
                alert('Could not save: ' + e.message);
                save.disabled = false;
                save.textContent = 'Save';
            }
        });
    }
    async function loadJson(path) {
        try {
            var res = await fetch(DB + path + '.json?t=' + Date.now(), { cache: 'no-store' });
            if (res.ok) return (await res.json()) || {};
        } catch (e) { console.error('Load failed:', path, e); }
        return {};
    }
    async function init() {
        var cards = document.querySelectorAll('.roster-card');
        cards.forEach(function (card) {
            if (!card.dataset.id) card.dataset.id = keyOf(card.querySelector('.roster-name').textContent.trim());
        });
        var results = await Promise.all([loadJson('/adminPhotos'), loadJson('/adminRoster')]);
        var photos = results[0], roster = results[1];
        cards.forEach(function (card) {
            var avatar = card.querySelector('.roster-avatar');
            if (!avatar) return;
            var id = card.dataset.id;
            var r = roster[id];
            if (r && typeof r === 'object') {
                if (r.name) card.querySelector('.roster-name').textContent = r.name;
                if (typeof r.title === 'string') card.querySelector('.roster-title').textContent = r.title;
                if (r.name) avatar.textContent = initials(r.name);
            }
            if (card.classList.contains('staff-slot')) {
                if (r && typeof r === 'object' && r.name) { card.style.display = ''; card.classList.remove('is-empty'); }
                else if (isAdmin) { card.style.display = ''; card.classList.add('is-empty'); }
            }
            if (photos[id]) showPhoto(avatar, photos[id]);
            if (isAdmin) {
                var actions = document.createElement('div');
                actions.className = 'card-actions';
                addPhotoButton(card, actions, avatar.classList.contains('has-photo'));
                addEditButton(card, actions);
                card.appendChild(actions);
            }
        });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
</script>
<!-- scmm-photos:end -->
"""

STAFF_DATA = [
    ("Lendon U. Sedurane", "Accountant 3 - Chief Accountant"),
    ("Karl Owen G. Bareng", "Accountant 2 - Receiving"),
    ("Rose Mae F. Solerano", "Accountant 1 - Disbursing"),
    ("John Mark Lagunday", "Auditor"),
    ("Reynaldo B. Piamonte", "Auditor"),
    ("Debbie C. Bonjoc", "Administrative Assistant 3"),
    ("Methyl M. Credo", "Administrative Assistant 2"),
    ("Mae P. Peligros", "Administrative Assistant 1 / ACMS Coordinator"),
    ("Joris Bong P. Lagra", "Hope Channel Media"),
    ("Joynob L. Santillan", "Maintenance Crew"),
    ("Eduard A. Credo", "Property Custodian"),
    ("Gervinly V. Cabil", "Security Guard"),
    ("Gerald E. Acoram", "Farm Manager"),
    ("Clifford B. Candog", "Farm Supervisor"),
]

def _initials(n):
    w = [x for x in re.sub(r'[^A-Za-z ]', ' ', n).split() if x]
    return (w[0][0] + (w[-1][0] if len(w) > 1 else '')).upper()

cards = "\n".join(
    '                    <div class="roster-card" data-id="staff-%d">\n'
    '                        <div class="roster-avatar">%s</div>\n'
    '                        <div class="roster-name">%s</div>\n'
    '                        <div class="roster-title">%s</div>\n'
    '                    </div>' % (i, _initials(n), n, t) for i, (n, t) in enumerate(STAFF_DATA, 1))
slots = "\n".join(
    '                    <div class="roster-card staff-slot" data-id="staff-%d" style="display:none">\n'
    '                        <div class="roster-avatar">+</div>\n'
    '                        <div class="roster-name">Empty slot</div>\n'
    '                        <div class="roster-title">Click Edit details to add a staff member</div>\n'
    '                    </div>' % i for i in range(15, 18))
cards = cards + "\n" + slots
STAFF = ('<!-- scmm-staff:start -->\n'
         '                <h3 class="roster-heading">Staff</h3>\n'
         '                <div class="roster-grid">\n' + cards + '\n                </div>\n\n'
         '                <!-- scmm-staff:end -->\n')

for a, b in (('<!-- scmm-photos:start -->', '<!-- scmm-photos:end -->'), ('<!-- scmm-staff:start -->', '<!-- scmm-staff:end -->')):
    s = re.sub(r'[ \t]*' + re.escape(a) + '.*?' + re.escape(b) + r'\n?', '', s, flags=re.S)
s = s.replace('<div class="placeholder-note">', STAFF + '                <div class="placeholder-note">', 1)
s = s.replace('</body>', BLOCK + '</body>', 1)
p.write_text(s, encoding='utf-8')
print('Done. Staff section (14 staff + 3 empty slots), photo upload and edit buttons added.')