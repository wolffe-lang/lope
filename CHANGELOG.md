# Changelog

## 0.1.0 — 2026-12-26

First experimental release of Lope, a frecency-based directory jumper. The
Linux x86-64 and macOS arm64 archives install one `lope` executable. Shell
integration is opt-in. The static Linux build for PAX is separate.

- Commands include `add`, `query`, `remove`, `list`, `clean`, `init`,
  `import` and `edit`. Lope can import Gump's store and retains its
  scores, visit counts and timestamps.
- Lope records directory visits and ranks matches by frecency. Its text
  store is written atomically, with syncs of both the data and directory.
  A failed save keeps the previous store and reports the error.
- Hooks support Bash, Zsh, Fish, fortsh and Pelt. `gi` uses a numbered
  menu if fzf is absent. The no-prefix jump is not available in Bash 3.2;
  explicit `g` and `gi` still work there.
- On Pelt, slashed directory words can change directory through `autocd`.
  Bare fuzzy words still use the command-not-found hook. Older Pelt
  versions without `autocd` keep the fuzzy hook.
- The matcher is Lope's own. Its ranking is checked against recorded
  results from Gump 0.2.7, and the query speed is tested separately.
