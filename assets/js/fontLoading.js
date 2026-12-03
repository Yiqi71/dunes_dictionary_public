const FONT_PATH = "/assets/fonts/subsets/";
const FAMILY_KEYS = ["logo", "chill", "condensed", "barlow", "stint", "home-barlow-500", "home-barlow-600"];
const groups = new Map();
const files = new Map();
const regions = new WeakMap();
const background = new Set();
const foreground = new Set();
let manifest;
let backgroundTask;
let backgroundTimer;
let backgroundEnabled = false;

function getManifest() {
    manifest ??= fetch(`${FONT_PATH}manifest.json`).then(response => {
        if (!response.ok) throw new Error("Font manifest unavailable");
        return response.json();
    });
    return manifest;
}

function downloadFont(file, priority) {
    if (!files.has(file)) {
        const request = fetch(FONT_PATH + file, { priority }).then(response => {
            if (!response.ok) throw new Error(`Font unavailable: ${file}`);
            return response.arrayBuffer();
        }).catch(error => {
            files.delete(file);
            throw error;
        });
        files.set(file, request);
    }
    return files.get(file);
}

function takeGroup(key, priority) {
    if (groups.has(key)) return groups.get(key);

    const request = getManifest().then(async entries => {
        if (!entries[key]) return {};
        const names = {};
        const faces = await Promise.all(entries[key].map(async ([file, family, weight]) => {
            const name = `Dunes-${key}-${family}`;
            names[family] = name;
            const data = await downloadFont(file, priority);
            return new FontFace(name, data, { weight: String(weight) }).load();
        }));
        faces.forEach(face => document.fonts.add(face));
        return names;
    }).catch(error => {
        groups.delete(key);
        throw error;
    });
    groups.set(key, request);
    return request;
}

function scheduleBackground() {
    if (!backgroundEnabled || backgroundTask || foreground.size || !background.size || backgroundTimer) return;
    backgroundTimer = window.setTimeout(() => {
        backgroundTimer = null;
        if (foreground.size) return;
        const key = background.values().next().value;
        if (!key) return;
        background.delete(key);
        backgroundTask = takeGroup(key, "low").catch(() => {}).finally(() => {
            backgroundTask = null;
            scheduleBackground();
        });
    }, 100);
}

export function prefetchFonts(keys, { next = false } = {}) {
    const pending = keys.filter(key => !groups.has(key));
    if (next) {
        const oldKeys = [...background];
        background.clear();
        [...pending, ...oldKeys].forEach(key => background.add(key));
    } else {
        pending.forEach(key => background.add(key));
    }
    scheduleBackground();
}

export function prefetchFocusedWord(language, wordId) {
    const keep = [wordFontKey("entry", language, wordId), wordFontKey("echoes", language, wordId)];
    for (const key of background) {
        if (/^(entry|echoes)-/.test(key) && !keep.includes(key)) background.delete(key);
    }
    prefetchFonts([keep[0], "panel-shared"], { next: true });
}

export function enableFontPrefetch() {
    backgroundEnabled = true;
    scheduleBackground();
}

export function prioritizeFonts(keys) {
    const request = Promise.all(keys.map(key => {
        background.delete(key);
        return takeGroup(key, "high");
    }));
    foreground.add(request);
    const done = () => {
        foreground.delete(request);
        scheduleBackground();
    };
    request.then(done, done);
    return request;
}

export function applyFontGroups(root, loaded = []) {
    FAMILY_KEYS.forEach(key => {
        const names = loaded.map(group => group[key]).filter(Boolean);
        if (names.length) {
            root.style.setProperty(`--dd-${key}`, names.map(name => `"${name}"`).join(", "));
        } else {
            root.style.removeProperty(`--dd-${key}`);
        }
    });
}

function waitForFonts(request, timeout, fallback) {
    let timer;
    return Promise.race([
        request.catch(() => fallback),
        new Promise(resolve => { timer = window.setTimeout(() => resolve(fallback), timeout); })
    ]).finally(() => window.clearTimeout(timer));
}

export function waitForFontGroups(keys, timeout = 550) {
    return waitForFonts(prioritizeFonts(keys), timeout, []);
}

export function startHomeFont(group, family, weight, priority = "low") {
    const selection = { ready: undefined };
    selection.request = getManifest().then(async entries => {
        const entry = entries[group]?.find(([, name, size]) => name === family && size === weight);
        if (!entry) return undefined;

        // Weight-specific names keep later downloads from changing a visible face.
        const alias = `Dunes-home-${group}-${family}-${weight}`;
        const data = await downloadFont(entry[0], priority);
        const face = await new FontFace(alias, data, { weight: String(weight) }).load();
        document.fonts.add(face);
        selection.ready = alias;
        return alias;
    }).catch(() => undefined);
    return selection;
}

export function waitForHomeFont(selection, timeout = 350) {
    return waitForFonts(selection.request, timeout, undefined);
}

export function prepareFontRegion(root, keys) {
    if (!root) return Promise.resolve();
    const signature = keys.join("|");
    const previous = regions.get(root);
    if (previous?.signature === signature) return previous.promise;

    root.classList.add("font-region-pending");
    const pending = { signature };
    pending.promise = waitForFontGroups(keys).then(loaded => {
        if (regions.get(root) !== pending) return;
        applyFontGroups(root, loaded);
        root.classList.remove("font-region-pending");
    });
    regions.set(root, pending);
    return pending.promise;
}

export function panelFontKeys(area, language, wordId) {
    const key = wordId == null ? `${area}-${language}` : `${area}-${language}-${wordId}`;
    return [key, "panel-shared", "world-shared"];
}

export function wordFontKey(area, language, wordId) {
    return `${area}-${language}-${wordId}`;
}
