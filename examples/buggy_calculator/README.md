# buggy_calculator

This is the bug-fix demo repository used by RepoPilot.

- Running `pytest -q` should produce `1 failed, 1 passed`.
- The expected repair is to change `add()` from `return a - b` to `return a + b`.
