import { describe, expect, it } from "vitest";
import { fmt, lynchVerdict } from "./utils.js";

describe("fmt", () => {
  it("adds a suffix to values", () => expect(fmt(12.5, "%")).toBe("12.5%"));
  it("shows N/A for null and undefined", () => {
    expect(fmt(null)).toBe("N/A");
    expect(fmt(undefined, "%")).toBe("N/A");
  });
  it("keeps zero", () => expect(fmt(0)).toBe("0"));
});

describe("lynchVerdict", () => {
  it("passes when PEG is under 1", () => {
    expect(lynchVerdict({ peg_ratio: 0.5, meets_lynch_target: true }).pass).toBe(true);
  });
  it("fails when PEG is 1 or higher", () => {
    const v = lynchVerdict({ peg_ratio: 2, meets_lynch_target: false });
    expect(v.pass).toBe(false);
    expect(v.text).toMatch(/misses/);
  });
  it("explains when PEG can't be computed", () => {
    expect(lynchVerdict({ peg_ratio: null }).text).toMatch(/can't be computed/);
  });
});
