import { describe, expect, it } from "vitest";
import { parseInline, parseMarkdown } from "../app/lib/markdown";

describe("parseInline", () => {
  it("parses code, bold, italic and safe https links", () => {
    const tokens = parseInline(
      "Use `soja` e **milho** com *braquiária* em [Embrapa](https://embrapa.br)."
    );
    expect(tokens).toEqual([
      { type: "text", value: "Use " },
      { type: "code", value: "soja" },
      { type: "text", value: " e " },
      { type: "strong", value: "milho" },
      { type: "text", value: " com " },
      { type: "em", value: "braquiária" },
      { type: "text", value: " em " },
      { type: "link", label: "Embrapa", href: "https://embrapa.br" },
      { type: "text", value: "." },
    ]);
  });

  it("blocks unsafe URI schemes such as javascript: and data:", () => {
    const tokens = parseInline(
      "[xss](javascript:alert(1)) e [data](data:text/html,hi)"
    );
    expect(tokens.some((t) => t.type === "link")).toBe(false);
    expect(tokens.map((t) => ("value" in t ? t.value : "")).join("")).toContain(
      "javascript:alert(1)"
    );
  });
});

describe("parseMarkdown", () => {
  it("parses headings, lists, quotes, hr, code fences and GFM tables", () => {
    const md = [
      "# Relatório",
      "",
      "Texto introdutório",
      "com continuação.",
      "",
      "- Item 1",
      "  continua aqui",
      "- Item 2",
      "",
      "| Sistema | Nota |",
      "|---|---|",
      "| Soja → Milho | 0,81 |",
      "",
      "> Aviso agronômico",
      "",
      "---",
      "",
      "```json",
      '{"ok": true}',
      "```",
    ].join("\n");

    const blocks = parseMarkdown(md);
    expect(blocks.map((b) => b.type)).toEqual([
      "heading",
      "paragraph",
      "list",
      "table",
      "quote",
      "hr",
      "code",
    ]);

    const table = blocks[3];
    expect(table?.type).toBe("table");
    if (table?.type === "table") {
      expect(table.headers).toHaveLength(2);
      expect(table.rows).toHaveLength(1);
    }
  });

  it("treats raw HTML tags as plain text without interpreting them", () => {
    const blocks = parseMarkdown("<script>alert(1)</script> <img src=x onerror=alert(1)>");
    expect(blocks).toHaveLength(1);
    expect(blocks[0]).toEqual({
      type: "paragraph",
      tokens: [
        {
          type: "text",
          value: "<script>alert(1)</script> <img src=x onerror=alert(1)>",
        },
      ],
    });
  });
});
