import axe from "axe-core";

/** Runs axe on a rendered container and fails listing every violation. */
export async function expectNoA11yViolations(container: HTMLElement): Promise<void> {
  const results = await axe.run(container, {
    // jsdom has no layout engine; contrast is covered by src/lib/contrast.test.ts.
    rules: { "color-contrast": { enabled: false } },
  });
  expect(
    results.violations.map(
      (violation) =>
        `${violation.id}: ${violation.help} → ${violation.nodes.map((node) => node.target.join(" ")).join(", ")}`,
    ),
  ).toEqual([]);
}
