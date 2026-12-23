export type InlineToken =
  | { type: "text"; value: string }
  | { type: "code"; value: string }
  | { type: "strong"; value: string }
  | { type: "em"; value: string }
  | { type: "link"; label: string; href: string };

export type MarkdownBlock =
  | { type: "heading"; level: number; tokens: InlineToken[] }
  | { type: "code"; language: string; text: string }
  | { type: "list"; ordered: boolean; items: InlineToken[][] }
  | { type: "quote"; tokens: InlineToken[] }
  | { type: "table"; headers: InlineToken[][]; rows: InlineToken[][][] }
  | { type: "hr" }
  | { type: "paragraph"; tokens: InlineToken[] };

const SAFE_URL_RE = /^https?:\/\/[^\s)]+$/i;
const HEADING_RE = /^(#{1,6})\s+(.+)$/;
const FENCE_RE = /^```([A-Za-z0-9_+-]*)\s*$/;
const HR_RE = /^\s*([-*_])(\s*\1){2,}\s*$/;
const UL_ITEM_RE = /^\s*[-*+]\s+(.+)$/;
const OL_ITEM_RE = /^\s*\d+[.)]\s+(.+)$/;
const QUOTE_RE = /^\s*>\s?(.*)$/;
const TABLE_SEP_RE = /^\s*\|?\s*:?-{2,}/;
const LINE_SPLIT_RE = /\r?\n/;
const INLINE_TOKEN_RE =
  /`([^`]+)`|\[([^\]]+)\]\(([^)\s]+)\)|\*\*([^*]+)\*\*|\*([^*\n]+)\*/g;

function createMatchedToken(match: RegExpExecArray): InlineToken {
  if (match[1] !== undefined) {
    return { type: "code", value: match[1] };
  }
  if (match[2] !== undefined && match[3] !== undefined) {
    return SAFE_URL_RE.test(match[3])
      ? { type: "link", label: match[2], href: match[3] }
      : { type: "text", value: match[0] };
  }
  if (match[4] !== undefined) {
    return { type: "strong", value: match[4] };
  }
  return { type: "em", value: match[5] ?? match[0] };
}

/**
 * Parses inline markdown (`code`, `[label](https://...)`, `**bold**`, `*italic*`)
 * into typed AST tokens without interpreting raw HTML.
 */
export function parseInline(text: string): InlineToken[] {
  const tokens: InlineToken[] = [];
  INLINE_TOKEN_RE.lastIndex = 0;
  let lastIndex = 0;

  for (
    let match = INLINE_TOKEN_RE.exec(text);
    match !== null;
    match = INLINE_TOKEN_RE.exec(text)
  ) {
    if (match.index > lastIndex) {
      tokens.push({ type: "text", value: text.slice(lastIndex, match.index) });
    }
    tokens.push(createMatchedToken(match));
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < text.length) {
    tokens.push({ type: "text", value: text.slice(lastIndex) });
  }
  return tokens;
}

function splitTableCells(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isTableStart(lines: string[], idx: number): boolean {
  const current = lines[idx] ?? "";
  const next = lines[idx + 1] ?? "";
  return /^\s*\|/.test(current) && TABLE_SEP_RE.test(next);
}

function isBlockStarter(lines: string[], idx: number): boolean {
  const line = lines[idx] ?? "";
  const trimmed = line.trim();
  return (
    trimmed === "" ||
    HR_RE.test(line) ||
    FENCE_RE.test(trimmed) ||
    HEADING_RE.test(trimmed) ||
    UL_ITEM_RE.test(line) ||
    OL_ITEM_RE.test(line) ||
    QUOTE_RE.test(line) ||
    isTableStart(lines, idx)
  );
}

/**
 * Parses a Markdown string into a typed block AST.
 * Never produces raw HTML strings or executes unsafe URI schemes.
 */
export function parseMarkdown(source: string): MarkdownBlock[] {
  const lines = source.split(LINE_SPLIT_RE);
  const blocks: MarkdownBlock[] = [];
  let idx = 0;

  while (idx < lines.length) {
    const line = lines[idx] ?? "";
    const trimmed = line.trim();

    if (!trimmed) {
      idx++;
      continue;
    }

    if (HR_RE.test(line)) {
      blocks.push({ type: "hr" });
      idx++;
      continue;
    }

    const fence = FENCE_RE.exec(trimmed);
    if (fence) {
      const language = fence[1] ?? "";
      const codeLines: string[] = [];
      idx++;
      while (idx < lines.length && (lines[idx] ?? "").trim() !== "```") {
        codeLines.push(lines[idx] ?? "");
        idx++;
      }
      if (idx < lines.length) idx++;
      blocks.push({ type: "code", language, text: codeLines.join("\n") });
      continue;
    }

    const heading = HEADING_RE.exec(trimmed);
    if (heading) {
      const level = Math.min(Math.max(heading[1]?.length ?? 2, 1), 4);
      blocks.push({
        type: "heading",
        level,
        tokens: parseInline(heading[2] ?? ""),
      });
      idx++;
      continue;
    }

    if (isTableStart(lines, idx)) {
      const headers = splitTableCells(line).map((cell) => parseInline(cell));
      idx += 2;
      const rows: InlineToken[][][] = [];
      while (idx < lines.length && /^\s*\|/.test(lines[idx] ?? "")) {
        rows.push(
          splitTableCells(lines[idx] ?? "").map((cell) => parseInline(cell))
        );
        idx++;
      }
      blocks.push({ type: "table", headers, rows });
      continue;
    }

    if (QUOTE_RE.test(line)) {
      const quoteLines: string[] = [];
      while (idx < lines.length) {
        const match = QUOTE_RE.exec(lines[idx] ?? "");
        if (!match) break;
        quoteLines.push(match[1] ?? "");
        idx++;
      }
      blocks.push({
        type: "quote",
        tokens: parseInline(quoteLines.join(" ")),
      });
      continue;
    }

    if (UL_ITEM_RE.test(line) || OL_ITEM_RE.test(line)) {
      const ordered = OL_ITEM_RE.test(line);
      const pattern = ordered ? OL_ITEM_RE : UL_ITEM_RE;
      const items: InlineToken[][] = [];

      while (idx < lines.length) {
        const match = pattern.exec(lines[idx] ?? "");
        if (!match) break;
        let text = match[1] ?? "";
        idx++;
        while (
          idx < lines.length &&
          /^\s{2,}\S/.test(lines[idx] ?? "") &&
          !UL_ITEM_RE.test(lines[idx] ?? "") &&
          !OL_ITEM_RE.test(lines[idx] ?? "")
        ) {
          text += " " + (lines[idx] ?? "").trim();
          idx++;
        }
        items.push(parseInline(text));
      }
      blocks.push({ type: "list", ordered, items });
      continue;
    }

    const paraLines: string[] = [trimmed];
    idx++;
    while (idx < lines.length && !isBlockStarter(lines, idx)) {
      paraLines.push((lines[idx] ?? "").trim());
      idx++;
    }
    blocks.push({ type: "paragraph", tokens: parseInline(paraLines.join(" ")) });
  }

  return blocks;
}
