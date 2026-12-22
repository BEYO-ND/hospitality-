import { dequeueSale, enqueueSale, isNetworkError, newClientKey, readQueue, writeQueue } from "./pos-offline-queue";

const scope = "test-scope";
const sale = {
  clientKey: newClientKey(),
  createdAt: "2026-12-22T10:00:00Z",
  terminalId: "t1",
  shiftId: "s1",
  propertyId: "p1",
  lines: [{ description: "Tea", quantity: 1, unitPrice: "2.0000" }],
  tenders: [{ method: "cash", amount: 2 }],
  taxInclusive: false,
  discount: 0,
  tipAmount: 0,
  serviceCharge: 0,
};

beforeEach(() => localStorage.clear());

test("queues, reads and removes sales in order", () => {
  expect(readQueue(scope)).toEqual([]);
  enqueueSale(scope, sale);
  const second = { ...sale, clientKey: newClientKey() };
  enqueueSale(scope, second);
  expect(readQueue(scope).map((item) => item.clientKey)).toEqual([sale.clientKey, second.clientKey]);

  dequeueSale(scope, sale.clientKey);
  expect(readQueue(scope).map((item) => item.clientKey)).toEqual([second.clientKey]);
});

test("survives corrupt storage", () => {
  localStorage.setItem(`pos-offline-queue:${scope}`, "not json");
  expect(readQueue(scope)).toEqual([]);
  writeQueue(scope, [sale]);
  expect(readQueue(scope)).toHaveLength(1);
});

test("recognizes network failures only", () => {
  expect(isNetworkError(new TypeError("Failed to fetch"))).toBe(true);
  expect(isNetworkError(new Error("NetworkError when attempting to fetch resource."))).toBe(true);
  expect(isNetworkError(new Error("409: Unit is blocked"))).toBe(false);
});
