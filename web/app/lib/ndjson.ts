export async function readNdjsonStream<T>(
  response: Response,
  onEvent: (event: T) => void
): Promise<void> {
  if (!response.body) {
    throw new Error("A resposta não possui stream legível.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  for (;;) {
    const { value, done } = await reader.read();
    if (value) {
      buffer += decoder.decode(value, { stream: true });
    }

    let newlineIdx = buffer.indexOf("\n");
    while (newlineIdx >= 0) {
      const line = buffer.slice(0, newlineIdx).trim();
      buffer = buffer.slice(newlineIdx + 1);
      if (line) {
        onEvent(JSON.parse(line) as T);
      }
      newlineIdx = buffer.indexOf("\n");
    }

    if (done) {
      const tail = (buffer + decoder.decode()).trim();
      if (tail) {
        onEvent(JSON.parse(tail) as T);
      }
      break;
    }
  }
}
