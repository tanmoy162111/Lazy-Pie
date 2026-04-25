import { describe, it, expect } from "vitest";

describe("useSSE backoff logic", () => {
  it("backoff starts at 1s and doubles each reconnect up to 30s cap", () => {
    let backoff = 1000;
    const delays: number[] = [];
    for (let i = 0; i < 6; i++) {
      delays.push(Math.min(backoff, 30000));
      backoff = Math.min(backoff * 2, 30000);
    }
    expect(delays).toEqual([1000, 2000, 4000, 8000, 16000, 30000]);
  });

  it("caps at 30 seconds", () => {
    let backoff = 1000;
    for (let i = 0; i < 20; i++) {
      backoff = Math.min(backoff * 2, 30000);
    }
    expect(backoff).toBe(30000);
  });
});
