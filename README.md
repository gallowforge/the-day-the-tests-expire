# The day the tests expire

Test suites carry certificates, and each has its last day written inside. Do projects replace them before that day, or only after? A program read the history of 322 much-starred projects and found 378 last days of test certificates that have passed. Of the 257 that still had their certificate 90 days before, hardly any (11) were dealt with in time.

**What to do:** let a check fail 180 days early. The script [`last-days`](last-days) does that. Its price is a red build while nothing is broken yet.

**Read the paper:** [5 pages](public/the-day-the-tests-expire.pdf). Preprint, not peer reviewed.

**Move through it:** [every certificate we found, drawn as a thread](https://gallowforge.dev/last-day/) that goes slack on its last day. The same data [as a film](https://gallowforge.dev/last-day/the-last-day.mp4), 55 seconds.

![Test certificates go long before the last day or only after it, hardly ever just before](public/social.png)

## The answer

| the 378 last days that have passed | |
|---|---|
| no certificate left 90 days before | 101 |
| dealt with in the last 90 days before the day | 11 |
| in the 30 days after it | 75 |
| later | 47 |
| not yet: the old certificate is still there | 124 |
| not followed: the certificate came less than 90 days before | 20 |

At two false dates, where nothing should happen, there is no such step.

**The limits.** We ran no test: a certificate that has run out may do no harm. Certificates made at run time, in key stores or in source code are not seen, so careful projects are partly missing.

## List the last days in your own repository

`last-days` is one file. It needs a POSIX shell, `git`, `openssl` and `awk`; tried on Linux and on macOS with the tools that come with it. Copy it into your repository, or call it from there by its path:

```
sh last-days                                # every last day, the earliest first
sh last-days --fail 180                     # ends with 1 if one is nearer than 180 days, or past
sh last-days --fail 180 --skip 'old/*'      # leaves out what is meant to have run out
```

It reads the files that git tracks and that end in `.pem`, `.crt`, `.cer` or `.cert`, in any case, with every certificate in them. It does not see key stores, certificates inside source code, or submodules.

## A forecast you can check

Another 51 last days fall in 2027 and 2028. We forecast how many will be dealt with in time, only after the day, or not at all, and sealed the list and the numbers on 25 December 2026 (`forecast/`, `stamps/`). From 1 July 2029 anyone can score them:

```
python3 src/score.py       # reads the same projects again with git; runs nothing of theirs
```

If it has run before, first move the folders `work/score` and `work/clones` away, or it uses the old copies.

## Build it

```
./make.py                  # tests, forecast, every number, figure and page again, from data/
```

Needs Linux with Python 3, `git`, OpenSSL 3.4 or later, `poppler` and [`uv`](https://docs.astral.sh/uv/). The first build fetches the pinned tools of the paper kit. The sealed forecast must come out the same, or the build stops.

## Where things are

| | |
|---|---|
| `PLAN.md`, `stamps/` | the plan, fixed before the first counted history was read, and the time stamps (`ots verify`) |
| `data/frame.csv` | the 4,000 repositories |
| `last-days` | the script above |
| `data/certs-corrected.csv` | the table the paper reads. One line for each certificate: last day, when it came, when it went, and how |
| `data/certs.csv` | the same table as it was sealed with the forecast. In 20 lines it says `removed` although the same commit put another certificate in its place, in 13 of them a later one; the forecast comes out the same from both |
| `src/replaced.py` | makes the corrected table from the sealed one and the histories |
| `src/history.py`, `src/der.py` | read a history; read a certificate |
| `src/measure.py`, `src/judge.py` | the measures and the forecast rule; the verdicts on the predictions |
| `src/recount.py` | a second count of when the certificates were gone, by another way; it does not test how |
| `forecast/` | the sealed list and the forecast |
| `tests/` | tests with a planted answer, one of them with no effect; the script on made-up repositories |
| `paper/`, `paper-kit/` | text and figures; the program that sets the paper and checks it |
| `SHA256SUMS` | the hash of every file here: `sha256sum -c SHA256SUMS` |

Projects stand in the data by number. The programs here can turn a number back into a name; the paper names no project beside its result. A certificate that has run out in a test is no security fault.

## Who

By Ali Husain, [gallowforge.dev](https://gallowforge.dev/). The author set the goals and directed the study; language models wrote the programs and the text. The paper says which model did what.

Code: MIT (`LICENSE-CODE.txt`). Text, data and figures: CC BY 4.0 (`LICENSE-TEXT.txt`). To cite: `CITATION.cff`.
