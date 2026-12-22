import { useToastStore } from "../components/ui/toast";
import { createQueryClient } from "./query-client";

beforeEach(() => {
  useToastStore.setState({ toasts: [] });
});

test("failed mutations are toasted by default", async () => {
  const client = createQueryClient();
  const mutation = client.getMutationCache().build(client, {
    mutationFn: async () => {
      throw new Error("409: Unit is blocked");
    },
  });
  await mutation.execute(undefined).catch(() => {});
  const [item] = useToastStore.getState().toasts;
  expect(item.message).toBe("409: Unit is blocked");
  expect(item.variant).toBe("error");
});

test("a mutation with its own onError is not double-toasted", async () => {
  const client = createQueryClient();
  const handled = vi.fn();
  const mutation = client.getMutationCache().build(client, {
    mutationFn: async () => {
      throw new Error("boom");
    },
    onError: handled,
  });
  await mutation.execute(undefined).catch(() => {});
  expect(handled).toHaveBeenCalled();
  expect(useToastStore.getState().toasts).toHaveLength(0);
});
