import { describe, expect, it } from "vitest";
import { investigationStage } from "./investigationProgress";

describe("investigationStage", () => {
  it("uses elapsed time for local runs", () => {
    expect(investigationStage("local", 5, null)).toBe("searching");
    expect(investigationStage("local", 20, null)).toBe("judging");
  });

  it("advances convex stages when skeleton and graph data arrive", () => {
    expect(
      investigationStage("convex", 2, { status: "queued", nodeCount: 0, edgeCount: 0, revision: 0 }),
    ).toBe("searching");
    expect(
      investigationStage("convex", 3, { status: "researching", nodeCount: 1, edgeCount: 0, revision: 1 }),
    ).toBe("judging");
    expect(
      investigationStage("convex", 10, { status: "researching", nodeCount: 4, edgeCount: 2, revision: 2 }),
    ).toBe("building");
  });
});