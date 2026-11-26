const PORT = 9614;
const BASE = `http://127.0.0.1:${PORT}`;
// امتدادات الملفات اللي البرنامج يلقطها تلقائيًا بدل تحميل المتصفح (زي IDM)
const EXTS = /\.(zip|rar|7z|iso|exe|msi|apk|dmg|mp4|mkv|avi|mov|webm|mp3|m4a|flac|wav|pdf|tar|gz|xz|bz2|deb|rpm|img|torrent)$/i;

async function send(url, referer) {
  try {
    const r = await fetch(`${BASE}/add?url=${encodeURIComponent(url)}&referer=${encodeURIComponent(referer || "")}`);
    return r.ok;
  } catch (e) {
    return false;
  }
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: "link", title: "تحميل الرابط بـ Turbo Downloader", contexts: ["link"] });
  chrome.contextMenus.create({ id: "media", title: "تحميل الفيديو/الصوت بـ Turbo Downloader", contexts: ["video", "audio", "image"] });
  chrome.contextMenus.create({ id: "page", title: "تحميل فيديو الصفحة دي بـ Turbo Downloader", contexts: ["page"] });
  chrome.storage.local.get({ intercept: true }, () => {});
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  const url = info.menuItemId === "link" ? info.linkUrl
            : info.menuItemId === "media" ? (info.srcUrl && !info.srcUrl.startsWith("blob:") ? info.srcUrl : tab.url)
            : tab.url;
  send(url, tab && tab.url);
});

chrome.action.onClicked.addListener((tab) => send(tab.url, ""));

// لقط التحميلات العادية وتحويلها للبرنامج
chrome.downloads.onCreated.addListener(async (item) => {
  const { intercept } = await chrome.storage.local.get({ intercept: true });
  if (!intercept) return;
  const url = item.finalUrl || item.url;
  if (!/^https?:/i.test(url)) return;
  const name = (item.filename || url.split("?")[0]);
  if (!EXTS.test(name) && !EXTS.test(url.split("?")[0])) return;
  if (await send(url, item.referrer)) {
    chrome.downloads.cancel(item.id);
    chrome.downloads.erase({ id: item.id });
  }
});
