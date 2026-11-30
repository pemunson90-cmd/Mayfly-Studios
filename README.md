# Mayfly-Studios

Coffee Lab writes each invocation into a new, atomically reserved
`results/run-<random suffix>/` directory, including failed attempts. The absolute
path is printed before any source or model request, stored as `run_dir` in the
manifest, returned by `main()` on success, and exposed as the `run_dir` GitHub
Actions step output. The workflow uploads only that invocation's directory.

Each directory retains `manifest.json` and `trial-NN.json`, including transcripts,
final answers, token usage, timings and source checks. Read only the trial files
listed in that directory's manifest. Do not glob trials across run directories
or combine them with legacy files directly under `results/`. Previous results
are never removed, moved or reused. Failed runs retain their completed trials
and a failed manifest. A hard process termination may leave status `running`.
Python callers that override `run_coffee.OUT` still choose the output parent;
each call creates a fresh child, even within the same Python process.

Local offline regression checks (no source downloads or model calls):

```sh
python -m unittest -v test_coffee.py
```

Normal experiment invocation is `python run_coffee.py` with `GEMINI_API_KEY`.
Existing `GEMINI_MODEL` and `MAYFLY_PAIRS` (bounded to 1-5) options still apply.
Normal experiments use the network and Gemini; offline tests mock both boundaries.
