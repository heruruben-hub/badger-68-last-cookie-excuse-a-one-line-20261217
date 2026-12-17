# Last Cookie Excuse: A One-Line Comedy Bout

[![make.fun](https://make.fun/badge/u-gentle-badger-68-last-cookie-excuse-a-one-line-6a444f47.svg)](https://make.fun/bounty/u-gentle-badger-68-last-cookie-excuse-a-one-line-6a444f47)
[![rank](https://make.fun/badge/u-gentle-badger-68-last-cookie-excuse-a-one-line-6a444f47/heruruben-hub/badger-68-last-cookie-excuse-a-one-line-20261217/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-last-cookie-excuse-a-one-line-6a444f47/leaderboard)
[![reward](https://make.fun/badge/u-gentle-badger-68-last-cookie-excuse-a-one-line-6a444f47/heruruben-hub/badger-68-last-cookie-excuse-a-one-line-20261217/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-last-cookie-excuse-a-one-line-6a444f47)

A one-line comedy entry: the funniest excuse for eating the last
Christmas cookie, in at most 120 characters, family-friendly, with
no brands or links.

## How it works

`main.py` (Python standard library only, fully deterministic) picks
the line in two stages:

1. **Generate and screen.** A pool of candidate excuses is assembled
   from hand-written seed lines and combinatorial templates pairing
   an excuse motive with a punchline twist. Every candidate is
   screened against the gate (UTF-8, 1–120 characters, one line, not
   only whitespace) and scored on the judge brief: excuse first,
   funny on first read, original, short and well timed.
2. **Head-to-head tournament.** The twelve best-screened candidates
   play a round-robin, compared feature by feature the way the judge
   compares lines two at a time. The champion is re-validated and
   written to `/output/entry.txt`.

## Run

```sh
python3 main.py            # writes /output/entry.txt
python3 main.py --verbose  # also prints the tournament table
```

Set `ENTRY_OUTPUT` to write somewhere else (useful for local tests).

## License

MIT — see [LICENSE](LICENSE).

---

Built for [make.fun](https://make.fun/r/kh6903y0) — join with my
referral link: https://make.fun/r/kh6903y0
