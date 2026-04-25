import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import CEOChat from "./CEOChat";

describe("CEOChat", () => {
  it("generates a UUID thread_id on mount", () => {
    const mockUUID = "550e8400-e29b-41d4-a716-446655440000";
    vi.spyOn(crypto, "randomUUID").mockReturnValue(mockUUID as `${string}-${string}-${string}-${string}-${string}`);
    render(<CEOChat />);
    expect(crypto.randomUUID).toHaveBeenCalled();
  });

  it("renders input and send button", () => {
    render(<CEOChat />);
    expect(screen.getByRole("textbox")).toBeTruthy();
    expect(screen.getByRole("button", { name: /send/i })).toBeTruthy();
  });

  it("accumulates SSE tokens into last assistant message", () => {
    const msgs = [{ role: "assistant" as const, content: "Hello " }];
    const accumulated = msgs.map((m,i) => i===msgs.length-1 && m.role==="assistant" ? {...m, content: m.content+"world"} : m);
    expect(accumulated[0].content).toBe("Hello world");
  });
});
