const cb = document.getElementById("i");
chrome.storage.local.get({ intercept: true }, (v) => (cb.checked = v.intercept));
cb.onchange = () => chrome.storage.local.set({ intercept: cb.checked });
