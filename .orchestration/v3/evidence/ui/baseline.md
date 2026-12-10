# ui: baseline web suites before any change

Worktree ~/tacit-wt/v3-ui, branch v3/ui at 33b1ec4 (= main). Node v24.22.3, npm ci done 2026-12-10 17:33 UTC.
Run 2026-12-10 17:33-17:38 UTC.

| Check | Command (in web/) | Result |
|---|---|---|
| Types | npm run typecheck | exit 0 |
| Lint | npm run lint | exit 0, 0 warnings |
| Unit | npx vitest run | 10 files, 57 passed |
| Build | npm run build | exit 0 |
| Browser, mock | npx playwright test --project=smoke (mock dev server :5719) | 119 passed (3.4m) |
