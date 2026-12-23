import { describe, expect, it } from "vitest";
import { readNdjsonStream } from "../app/lib/ndjson";

function streamFromChunks(chunks: string[]): Response {
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(chunk));
      }
      controller.close();
    },
  });
  return new Response(stream);
}

describe("readNdjsonStream", () => {
  it("reads multiple events, split chunks, and trailing line without newline", async () => {
    const response = streamFromChunks([
      '{"etapa":"climate"}\n{"eta',
      'pa":"vegetation"}\n\n{"etapa":"rotations"}',
    ]);
    const events: Array<{ etapa: string }> = [];
    await readNdjsonStream<{ etapa: string }>(response, (ev) => {
      events.push(ev);
    });
    expect(events).toEqual([
      { etapa: "climate" },
      { etapa: "vegetation" },
      { etapa: "rotations" },
    ]);
  });

  it("throws when response has no readable body", async () => {
    const response = new Response(null);
    await expect(readNdjsonStream(response, () => {})).rejects.toThrow();
  });
});
