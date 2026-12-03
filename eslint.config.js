import javascript from "@eslint/js";
import typescript from "typescript-eslint";

export default typescript.config(
  { ignores: ["node_modules/", "dist/", "coverage/", "reports/", ".stryker-tmp/", ".aws-sam/", "_diag/"] },
  javascript.configs.recommended,
  ...typescript.configs.strictTypeChecked,
  {
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
  },
  {
    files: ["eslint.config.js"],
    ...typescript.configs.disableTypeChecked,
  },
);
