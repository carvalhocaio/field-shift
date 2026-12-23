import { describe, expect, it } from "vitest";
import {
  formatCoord,
  formatNumber,
  formatReais,
  formatSigned,
  formatSignedReais,
  monthName,
} from "../app/lib/format";

describe("format helpers", () => {
  it("formats Brazilian currency and signed deltas", () => {
    expect(formatReais(3450.6)).toBe("R$ 3.451");
    expect(formatSignedReais(420)).toBe("+R$ 420");
    expect(formatSignedReais(-150)).toBe("-R$ 150");
  });

  it("formats numbers, signed numbers, coords and month names", () => {
    expect(formatNumber(12.34, 1)).toBe("12,3");
    expect(formatSigned(0.14, 2)).toBe("+0,14");
    expect(formatCoord(-12.8)).toBe("-12,8");
    expect(monthName(1)).toBe("jan");
    expect(monthName(12)).toBe("dez");
  });

  it("returns em-dash safely for null, undefined, or NaN", () => {
    expect(formatNumber(undefined, 2)).toBe("—");
    expect(formatNumber(null, 1)).toBe("—");
    expect(formatNumber(Number.NaN, 1)).toBe("—");
    expect(formatSigned(undefined)).toBe("—");
    expect(formatReais(undefined)).toBe("—");
    expect(formatSignedReais(null)).toBe("—");
  });
});
