# POS operator guide

For the Point of Sale screen (`Sales → POS`). Roles: **cashier** sells and opens
shifts; **supervisor** can also discount, void, request refunds and close
shifts; **manager** additionally approves refunds and manages terminals.

## 1. Prepare the terminal

1. A platform/tenant administrator creates the terminal (property, code, name,
   and the stock warehouse to issue sold items from).
2. Pair the shared tablet: an administrator issues a pairing token
   (`POST /api/v1/pos/terminals/{id}/pairing-token`, valid 15 minutes) and the
   tablet redeems it at `POST /api/v1/pos/sessions` with a cashier's
   email/password. The cashier session is short (default 4 hours,
   `HOSPITALITY_POS_SESSION_TTL_MINUTES`).
3. Sign out when leaving the tablet - the session belongs to the person who
   opened it.

## 2. Open a shift

1. Pick the terminal, enter the **opening float** (cash in the drawer) and press
   **Open shift**.
2. Only one shift can be open per terminal.
3. The drawer panel shows **Expected** cash and the payments/in/out breakdown,
   refreshed every few seconds.

## 3. Sell

- Tap a product or use the search box. Scanners type into the **Scan barcode
  or QR** field and press Enter.
- Change quantities with the − / + buttons, remove lines with the bin.
- Optional: apply a ticket discount (supervisor), enter a **Tip**, or add a
  **Service charge** (5% / 10% quick buttons). The distribution settings shown
  under the fields come from the server.
- For a **room charge**, enter the guest's **Guest folio** id; the amount is
  posted to that folio when the payment is taken.
- Park a ticket with **Hold sale**; resume it from the **Held sales** list on
  any terminal that has an open shift.

### Keyboard shortcuts

| Key | Action |
|---|---|
| `/` | Focus the table search |
| `n` | Jump to the first create form |
| `F2` | Focus the scan field |
| `Ctrl/Cmd + Enter` | Charge the cart |
| `+` / `-` | Change the last line quantity |
| `Ctrl/Cmd + S` | Submit the form you are in |
| `Esc` | Close menus / blur |
| `?` | Shortcut help |

## 4. Take payment

- Add one or more tenders (cash, card, room charge, wallet) with **Add
  payment**; the remaining balance updates. Split payments are supported.
- **Charge** stays disabled until the tenders cover the amount due.
- The receipt is stored with the sale. Print or reprint it from **Recent
  sales** (thermal receipt layout).

## 5. Returns and refunds

1. In **Recent sales** press **Return** on the original sale. The dialog lists
   the sale lines with sold quantities.
2. Enter the returned quantity per line (never more than sold/remaining) and a
   reason, then **Request refund**. The refund references the original receipt.
3. A manager approves or rejects it in **Pending refunds** (the requester
   cannot approve their own refund). A full refund returns the stock.

## 6. Shift closing (runbook)

1. Stop selling on the terminal.
2. Count the cash in the drawer and enter **Counted cash**, then **Close
   shift**.
3. Compare **Expected** (float + cash payments + cash in − cash out) with the
   counted amount. The variance is reported and stored on the shift.
4. Take the **Z report** (loads automatically after closing) and print it. Keep
   it with the cash bag.
5. Drop excess cash in the safe during the shift with **Safe drop** rather than
   carrying it all day.
6. Investigate any variance before leaving: X report, payment list, refunds.
7. Hand over the counted drawer and the printed Z report.

An **X report** can be taken at any time and does not affect the shift.

## 7. Offline mode

- If the connection drops, charges are queued on the device ("N sale(s)
  queued") and replayed automatically when the browser is back online. Each
  sale has a stable client key, so replay never duplicates a sale, line or
  payment.
- Do not clear the browser storage while sales are queued.
- Use **Sync now** after reconnecting, and verify the queued count is zero.

## 8. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| No products | Menu items must be active and have a current price |
| "Open a shift before charging" | Open a shift on the terminal |
| "This terminal already has an open shift" | Close the shift first |
| "You cannot assign a role with permissions you do not have" | A manager must grant the role |
| "A refund must be approved by a different user" | Another manager approves it |
| 401 on the tablet | Pairing token or cashier session expired - sign in again |
| Sale stuck queued | Check the connection, press **Sync now**; queued sales survive a reload |

See also: `docs/deployment.md` and `docs/runbooks/backup-restore.md`.
