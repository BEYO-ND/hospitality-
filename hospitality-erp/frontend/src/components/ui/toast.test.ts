import { useToastStore, toast } from "./toast";

beforeEach(() => {
  useToastStore.setState({ toasts: [] });
});

test("pushes and dismisses a toast", () => {
  toast("reservation created", "success");
  const [item] = useToastStore.getState().toasts;
  expect(item.message).toBe("reservation created");
  expect(item.variant).toBe("success");
  useToastStore.getState().dismiss(item.id);
  expect(useToastStore.getState().toasts).toHaveLength(0);
});

test("auto-dismisses after the timeout", () => {
  vi.useFakeTimers();
  try {
    toast("saved");
    expect(useToastStore.getState().toasts).toHaveLength(1);
    vi.advanceTimersByTime(5000);
    expect(useToastStore.getState().toasts).toHaveLength(0);
  } finally {
    vi.useRealTimers();
  }
});

test("carries an action link", () => {
  const onClick = vi.fn();
  toast("view deleted", "info", { label: "Undo", onClick });
  const [item] = useToastStore.getState().toasts;
  expect(item.action?.label).toBe("Undo");
  item.action?.onClick();
  expect(onClick).toHaveBeenCalledTimes(1);
});
