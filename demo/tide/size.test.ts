import { expect, test } from "bun:test";
import { humanSize } from "./size";

test("small files stay in bytes", () => {
  expect(humanSize(512)).toBe("512 B");
});

test("a full kilobyte rolls over", () => {
  expect(humanSize(1024)).toBe("1 KB");
});

test("large files keep one decimal", () => {
  expect(humanSize(1_610_612_736)).toBe("1.5 GB");
});
