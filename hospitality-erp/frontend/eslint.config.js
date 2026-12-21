import js from "@eslint/js";
import jsxA11y from "eslint-plugin-jsx-a11y";
import reactHooks from "eslint-plugin-react-hooks";
import globals from "globals";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist", "storybook-static", "node_modules"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ["**/*.{js,mjs}"],
    languageOptions: { globals: { ...globals.node } },
  },
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      globals: { ...globals.browser, ...globals.node },
    },
    plugins: {
      "react-hooks": reactHooks,
      "jsx-a11y": jsxA11y,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      ...jsxA11y.flatConfigs.recommended.rules,
      "jsx-a11y/label-has-associated-control": [
        "error",
        { assert: "either", depth: 3, controlComponents: ["Input", "Select", "Textarea", "Combobox", "Checkbox"] },
      ],
      // Spacing stays on the 4/8px scale: no arbitrary px values for padding,
      // margin, gap or space utilities. Arbitrary rem values for layout
      // dimensions (w-[34rem]) remain allowed.
      "no-restricted-syntax": [
        "error",
        {
          selector:
            "Literal[value=/\\b(p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|space-x|space-y)-\\[\\d+(\\.\\d+)?px\\]/]",
          message: "Use the 4/8px spacing scale instead of arbitrary px spacing utilities.",
        },
      ],
    },
  },
);
