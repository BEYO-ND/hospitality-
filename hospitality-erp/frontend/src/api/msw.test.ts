import { getPermissions, listReservations, listStockBalances } from "../api";
import "./../test/msw/server";

test("generated OpenAPI handlers answer list endpoints", async () => {
  await expect(getPermissions("token")).resolves.toEqual([]);
  await expect(listReservations("token")).resolves.toEqual([]);
  await expect(listStockBalances("token")).resolves.toEqual([]);
});
