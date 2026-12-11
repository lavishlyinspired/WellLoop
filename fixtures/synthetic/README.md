# Synthetic fixtures

The demo store is generated deterministically by `wellloop/seed.py`; there are
no personal records in this repository.

Rebuild it with:

```bash
make sample
# or
.venv/bin/python scripts/build_sample.py --reset
```

The generator plants a known effect: afternoon caffeine tends to delay sleep
onset and lower next-day energy, and avoiding it during the intervention
improves both. That makes the analytics testable and the demo honest.
