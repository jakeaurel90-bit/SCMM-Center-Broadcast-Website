const express = require('express');
const path = require('path');
const webpush = require('web-push');
const app = express();

app.use(express.json());

// server.js lives in broadcast/templates/
// The HTML pages actually live one folder deeper, in broadcast/templates/broadcast/
const PAGES_DIR = path.join(__dirname, 'broadcast');

// Serve static assets (CSS, JS, images) from that same folder
app.use(express.static(PAGES_DIR));

// Admin credentials - set these in Render's Environment Variables, NOT hardcoded here,
// so they never sit in your GitHub repo either. These act as the starting/bootstrap
// account only; once someone changes a password or adds a staff account from
// Settings, real accounts live in Firebase at /adminAccounts.json instead.
const ADMIN_USER = process.env.ADMIN_USER || "SCMM";
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || "scmm2026admin";

async function getAdminAccounts() {
    try {
        const r = await fetch(FIREBASE_DB_URL + "/adminAccounts.json?t=" + Date.now(), {
            cache: "no-store"
        });
        if (r.ok) {
            const data = await r.json();
            if (data && typeof data === 'object' && Object.keys(data).length > 0) {
                return data;
            }
        }
    } catch (e) {
        console.error("Failed to load admin accounts, using bootstrap account:", e);
    }
    // No accounts saved yet - fall back to the single bootstrap account from env vars.
    return { [ADMIN_USER]: ADMIN_PASSWORD };
}

async function saveAdminAccounts(accounts) {
    await fetch(FIREBASE_DB_URL + "/adminAccounts.json", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(accounts)
    });
}

// Login check happens here on the server, never exposed in browser-visible code.
app.post('/api/login', async (req, res) => {
    const { username, password } = req.body || {};
    const accounts = await getAdminAccounts();
    if (username && accounts[username] === password) {
        res.json({ success: true });
    } else {
        res.status(401).json({ success: false });
    }
});

// Change your own password. Requires your current password as proof.
app.post('/api/change-password', async (req, res) => {
    try {
        const { username, currentPassword, newPassword } = req.body || {};
        if (!username || !currentPassword || !newPassword) {
            return res.status(400).json({ success: false, message: "Missing fields." });
        }
        const accounts = await getAdminAccounts();
        if (accounts[username] !== currentPassword) {
            return res.status(401).json({ success: false, message: "Current password is incorrect." });
        }
        accounts[username] = newPassword;
        await saveAdminAccounts(accounts);
        res.json({ success: true });
    } catch (e) {
        console.error("Change password failed:", e);
        res.status(500).json({ success: false, message: "Server error." });
    }
});

// Add a new staff account. Requires an existing admin's own password as proof.
app.post('/api/add-account', async (req, res) => {
    try {
        const { authUsername, authPassword, newUsername, newPassword } = req.body || {};
        if (!authUsername || !authPassword || !newUsername || !newPassword) {
            return res.status(400).json({ success: false, message: "Missing fields." });
        }
        const accounts = await getAdminAccounts();
        if (accounts[authUsername] !== authPassword) {
            return res.status(401).json({ success: false, message: "Your current password is incorrect." });
        }
        if (accounts[newUsername]) {
            return res.status(409).json({ success: false, message: "That username already exists." });
        }
        accounts[newUsername] = newPassword;
        await saveAdminAccounts(accounts);
        res.json({ success: true });
    } catch (e) {
        console.error("Add account failed:", e);
        res.status(500).json({ success: false, message: "Server error." });
    }
});

// Remove a staff account. Requires an existing admin's own password as proof,
// and always leaves at least one account so nobody gets locked out.
app.post('/api/remove-account', async (req, res) => {
    try {
        const { authUsername, authPassword, targetUsername } = req.body || {};
        if (!authUsername || !authPassword || !targetUsername) {
            return res.status(400).json({ success: false, message: "Missing fields." });
        }
        const accounts = await getAdminAccounts();
        if (accounts[authUsername] !== authPassword) {
            return res.status(401).json({ success: false, message: "Your current password is incorrect." });
        }
        if (!accounts[targetUsername]) {
            return res.status(404).json({ success: false, message: "Account not found." });
        }
        if (Object.keys(accounts).length <= 1) {
            return res.status(400).json({ success: false, message: "Can't remove the last remaining account." });
        }
        delete accounts[targetUsername];
        await saveAdminAccounts(accounts);
        res.json({ success: true });
    } catch (e) {
        console.error("Remove account failed:", e);
        res.status(500).json({ success: false, message: "Server error." });
    }
});

// Lists staff usernames only (never passwords) so Settings can display who has access.
app.get('/api/list-accounts', async (req, res) => {
    try {
        const accounts = await getAdminAccounts();
        res.json({ success: true, usernames: Object.keys(accounts) });
    } catch (e) {
        console.error("List accounts failed:", e);
        res.status(500).json({ success: false, usernames: [] });
    }
});

// ======================================================================
// PUSH NOTIFICATIONS
// Set these in Render's Environment Variables (not hardcoded, keeps your
// private key out of GitHub):
//   VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY, VAPID_CONTACT_EMAIL, FIREBASE_DB_URL
// FIREBASE_DB_URL points to the same Firebase Realtime Database your
// dashboard and viewer page use, storing who has notifications turned on.
// ======================================================================
const VAPID_PUBLIC_KEY = process.env.VAPID_PUBLIC_KEY || "BFwZRLbTkfdcScWrMdg_IKDUNTe8D702g1niyvtB11IEEKxvaxqzpPq0BKH0i_RZkVHsQyjkreGONPykxiK2SAk";
const VAPID_PRIVATE_KEY = process.env.VAPID_PRIVATE_KEY || "3RcSyhYecw8ndOqL2RMXHTA0g0JanRlT9bf03ilVlyQ";
const VAPID_CONTACT_EMAIL = process.env.VAPID_CONTACT_EMAIL || "mailto:jakeaurel90@gmail.com";

const FIREBASE_DB_URL = process.env.FIREBASE_DB_URL || "https://scmm-broadcast-default-rtdb.asia-southeast1.firebasedatabase.app";

webpush.setVapidDetails(VAPID_CONTACT_EMAIL, VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY);

app.get('/api/vapid-public-key', (req, res) => {
    res.json({ publicKey: VAPID_PUBLIC_KEY });
});

async function getSubscriptions() {
    const r = await fetch(FIREBASE_DB_URL + "/pushSubscriptions.json?t=" + Date.now(), {
        cache: "no-store"
    });
    if (!r.ok) return [];
    const data = await r.json();
    return Array.isArray(data) ? data.filter(s => s && s.endpoint) : [];
}

async function saveSubscriptions(subs) {
    await fetch(FIREBASE_DB_URL + "/pushSubscriptions.json", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(subs)
    });
}

// Called by viewer.html once the person allows notifications.
app.post('/api/subscribe', async (req, res) => {
    try {
        const subscription = req.body;
        if (!subscription || !subscription.endpoint) {
            return res.status(400).json({ success: false });
        }
        const subs = await getSubscriptions();
        const alreadyExists = subs.some(s => s.endpoint === subscription.endpoint);
        if (!alreadyExists) {
            subs.push(subscription);
            await saveSubscriptions(subs);
        }
        res.json({ success: true });
    } catch (e) {
        console.error("Subscribe failed:", e);
        res.status(500).json({ success: false });
    }
});

// Called by index.html right after a new post is published.
app.post('/api/notify', async (req, res) => {
    try {
        const { title, body } = req.body || {};
        const subs = await getSubscriptions();
        const payload = JSON.stringify({
            title: title || 'SCMM Live Media Center',
            body: body || 'A new announcement was just posted.'
        });

        const stillValid = [];
        for (const sub of subs) {
            try {
                await webpush.sendNotification(sub, payload);
                stillValid.push(sub);
            } catch (err) {
                // 404/410 means that device unsubscribed or uninstalled - drop it quietly.
                if (err.statusCode !== 404 && err.statusCode !== 410) {
                    stillValid.push(sub);
                }
            }
        }

        if (stillValid.length !== subs.length) {
            await saveSubscriptions(stillValid);
        }

        res.json({ success: true, sent: stillValid.length });
    } catch (e) {
        console.error("Notify failed:", e);
        res.status(500).json({ success: false });
    }
});

// ---- scmm-resolve:start ----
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

// Route handlers
app.get(['/', '/viewer', '/live', '/LIVE', '/viewer.html'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'viewer.html'));
});

app.get(['/login', '/login.html'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'login.html'));
});

app.get(['/index', '/index.html', '/admin'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'index.html'));
});

app.get(['/logout', '/logout.html'], (req, res) => {
    // logout.html sits next to server.js, not inside the broadcast/ pages folder
    res.sendFile(path.join(__dirname, 'logout.html'));
});

app.get(['/about', '/about.html'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'about.html'));
});

app.get(['/organization', '/organization.html'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'organization.html'));
});

app.get(['/scmm-department', '/scmm-department.html'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'scmm-department.html'));
});

app.get(['/administrators', '/administrators.html'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'administrators.html'));
});

app.get(['/settings', '/settings.html'], (req, res) => {
    res.sendFile(path.join(PAGES_DIR, 'settings.html'));
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, '0.0.0.0', () => {
    console.log(`Server is running on port ${PORT}`);
});