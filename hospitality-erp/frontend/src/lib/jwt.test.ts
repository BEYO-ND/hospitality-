import { decodeExp } from "./jwt";

function fakeToken(payload: Record<string, unknown>): string {
  const encode = (value: Record<string, unknown>) =>
    btoa(JSON.stringify(value)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  return `${encode({ alg: "HS256" })}.${encode(payload)}.signature`;
}

test("decodes the exp claim", () => {
  expect(decodeExp(fakeToken({ sub: "u1", exp: 1_800_000_000 }))).toBe(1_800_000_000);
});

test("returns null for malformed or missing claims", () => {
  expect(decodeExp("not-a-token")).toBeNull();
  expect(decodeExp(fakeToken({ sub: "u1" }))).toBeNull();
  expect(decodeExp("a.b.c")).toBeNull();
});
