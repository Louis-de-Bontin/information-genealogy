import { describe, expect, it } from "vitest";
import { normalizeUrl } from "../../../convex/lib/normalizeUrl";

describe("normalizeUrl", () => {
  it("strips www and tracking params", () => {
    expect(normalizeUrl("https://www.example.com/p?utm_source=x&a=1")).toBe(
      "https://example.com/p?a=1",
    );
  });

  it("maps twitter to x.com", () => {
    expect(normalizeUrl("https://twitter.com/foo")).toBe("https://x.com/foo");
  });
});