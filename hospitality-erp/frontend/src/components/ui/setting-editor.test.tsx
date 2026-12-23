import { fireEvent, render, screen } from "@testing-library/react";
import { SettingEditor } from "./setting-editor";

test("edits setting fields without raw JSON", () => {
  const onChange = vi.fn();
  render(<SettingEditor value={{ currency: "EUR", retries: 2 }} onChange={onChange} />);

  const names = screen.getAllByLabelText("Field name");
  expect(names[0]).toHaveValue("currency");
  expect(screen.getAllByLabelText("Value")[0]).toHaveValue("EUR");

  fireEvent.change(names[0], { target: { value: "currency_code" } });
  expect(onChange).toHaveBeenCalledWith({ currency_code: "EUR", retries: 2 }, true);
});

test("adds a field and reports invalid intermediate input", () => {
  const onChange = vi.fn();
  render(<SettingEditor value={{}} onChange={onChange} />);

  fireEvent.click(screen.getByRole("button", { name: /add field/i }));
  expect(onChange).toHaveBeenLastCalledWith({}, false);
  expect(screen.getByRole("alert")).toHaveTextContent(/every field needs a name/i);

  fireEvent.change(screen.getByLabelText("Field name"), { target: { value: "enabled" } });
  expect(onChange).toHaveBeenLastCalledWith({ enabled: "" }, true);
});
