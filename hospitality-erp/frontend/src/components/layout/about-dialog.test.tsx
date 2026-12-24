import { fireEvent, render, screen, within } from "@testing-library/react";
import { AboutDialog } from "./about-dialog";

test("shows the Hospitality Plus creator and contact details", () => {
  render(<AboutDialog open onClose={() => {}} />);

  const dialog = screen.getByRole("dialog", { name: "About Hospitality Plus" });
  expect(dialog).toHaveTextContent("BEYOND Software Creation");
  expect(dialog).toHaveTextContent("T.D Rasindu Dulshan Siriwardhana");
  expect(dialog).toHaveTextContent("BSc Engineering (Computer Engineering)");
  expect(within(dialog).getByRole("link", { name: /dulshansiriwardhanaofficial@gmail.com/i })).toHaveAttribute(
    "href",
    "mailto:dulshansiriwardhanaofficial@gmail.com",
  );
  expect(within(dialog).getByRole("link", { name: /\+94 76 398 7108/i })).toHaveAttribute("href", "tel:+94763987108");
});

test("closes through the dialog close control", () => {
  const onClose = vi.fn();
  render(<AboutDialog open onClose={onClose} />);
  fireEvent.click(screen.getByRole("button", { name: /close dialog/i }));
  expect(onClose).toHaveBeenCalledOnce();
});
