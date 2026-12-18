import { t } from "./messages";

test("returns a message by key", () => {
  expect(t("login.email")).toBe("Email");
});

test("interpolates parameters and keeps unknown placeholders", () => {
  expect(t("common.balance", { amount: "10.00" })).toBe("Balance: 10.00");
  expect(t("common.balance")).toBe("Balance: {amount}");
});
