import obsidianmd from 'eslint-plugin-obsidianmd';
export default [
  ...obsidianmd.configs.recommended,
  {
    files: ['packages/obsidian/src/**/*.ts', 'packages/core/src/**/*.ts'],
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
  },
];
