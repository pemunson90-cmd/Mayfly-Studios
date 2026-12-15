"""Launch check, added 2026-12-15 on Pat's yes.

The only question it answers: does run_coffee.py load without crashing?
It does not run the experiment, because that needs GEMINI_API_KEY and spends Gemini calls.
Run: python3 launch_check.py
"""
import importlib

coffee = importlib.import_module("run_coffee")
assert callable(coffee.main), "run_coffee.py has no main()"
print("launch check passed: run_coffee.py loads.")
