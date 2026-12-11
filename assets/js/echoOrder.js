const AUTHORS_SHOWN_LAST = new Set(["李雅伦", "雅伦", "陈飞樾"]);

export function getEchoesInDisplayOrder(comments = []) {
    if (!Array.isArray(comments)) return [];

    // Keep the original index because existing likes use it to identify a note.
    return comments.map((comment, index) => ({
        comment,
        index,
        showLast: AUTHORS_SHOWN_LAST.has(comment?.author?.zh?.trim())
    })).sort((a, b) => Number(a.showLast) - Number(b.showLast));
}
