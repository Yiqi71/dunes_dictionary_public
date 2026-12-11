// A fixed family order lets the browser choose supported glyphs on the first paint.
const originalFontStack = 'var(--dd-stint, "Dunes Unloaded"), var(--dd-barlow, "Dunes Unloaded"), var(--dd-chill, "Dunes Unloaded"), sans-serif';

export function applyStintFallbackToElement(element) {
    if (element) element.style.fontFamily = originalFontStack;
}

export function applyStintFallbackIn(root) {
    root?.querySelectorAll(".term-ori").forEach(applyStintFallbackToElement);
}
