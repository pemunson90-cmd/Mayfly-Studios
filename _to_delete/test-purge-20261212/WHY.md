# Test purge 2026-12-12

Archived under Pat's Dec 9 2026 rule: literal bare minimum testing; duplicate, redundant and prove-a-point tests go to the archive with a note. The only test kept in any repo is the smallest existing check that the tool starts without crashing. Nothing was deleted.

Mayfly-Studios had no launch check, so nothing is kept.

- test_coffee.py: unit tests of Coffee Lab scoring and trial bookkeeping with a mocked model call; never starts run_coffee.py, so it is not a launch check. Its step was removed from .github/workflows/coffee-lab.yml, which still runs the experiment itself.
