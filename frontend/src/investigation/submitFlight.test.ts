import { describe, expect, it } from "vitest";
import { createSubmitFlightGuard } from "./submitFlight";

describe("createSubmitFlightGuard", () => {
  it("allows only one in-flight submit until release", () => {
    const guard = createSubmitFlightGuard();
    expect(guard.tryAcquire()).toBe(true);
    expect(guard.tryAcquire()).toBe(false);
    expect(guard.isInFlight()).toBe(true);
    guard.release();
    expect(guard.isInFlight()).toBe(false);
    expect(guard.tryAcquire()).toBe(true);
  });
});