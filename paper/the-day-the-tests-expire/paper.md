::: abstract
Test suites carry certificates, and each has its last day written inside. Do projects replace them before that day, or only after? A program read the history of {{studied}} much-starred projects on GitHub and found {{early:n}} last days of test certificates that have passed. {{early:k}} of them had no certificate left [90 days]{.typed reason="parameter fixed in the plan"} before. [Of the {{n}} that still had theirs, hardly any ({{anybefore:k}}) were dealt with in time]{.claim holds="anybefore.hi < 0.1"}: {{anymonth:k}} were in the [30 days]{.typed reason="parameter fixed in the plan"} after the day, {{anylater:k}} later, and at {{still:k}} the old certificate is still there. [Replacements went from {{rate.before}} of those still open in the [30 days]{.typed reason="parameter fixed in the plan"} before to {{rate.after}} in the [30 days]{.typed reason="parameter fixed in the plan"} after, {{jump.diff}} more per [100]{.typed reason="unit in which shares are told"} ({{jump.diff:ci}})]{.claim holds="jump.diff.lo > 0"}, and [at two false dates there is no such step]{.claim holds="p2.answer.v == 1"}. In [2027]{.typed reason="a year of the calendar"} and [2028]{.typed reason="a year of the calendar"} another {{coming}} last days come; we forecast that {{fc.late}} ({{fc.late:ci}}) will be dealt with only after the day. **What to do:** let a check fail [180 days]{.typed reason="parameter fixed in the plan"} early. Its price is a red build while nothing is broken yet. [We ran no test: a certificate that has run out may do no harm. Those made at run time, in key stores or in source code are not seen, so careful projects are partly missing.]{.limit}
:::

# The answer {#answer}

In August [2007]{.typed reason="a year of the calendar"} somebody told the Python project that a certificate in its tests would run out in February [2013]{.typed reason="a year of the calendar"}. It was dealt with in [2010]{.typed reason="a year of the calendar"} [@cpython45392]. In November [2009]{.typed reason="a year of the calendar"} those of another project ran out and, says its report, all tests of two code lines failed. Two years later: "November is here again; do we need to fix this another time?" [@mozilla531590]. One day was met early, the other late. Which is usual?

![](figures/lastday.toml)

**The words.** The *last day* of a certificate is the day after which programs reject it. A project's certificates with the same last day are one *case*. It is *met* when at least half of them are gone, *in time* if before the last moment. We follow every case whose certificates were in place [90 days]{.typed reason="parameter fixed in the plan"} before. Of all {{early:n}} past last days, {{early:k}} had nothing left [90 days]{.typed reason="parameter fixed in the plan"} before, and {{came}} got their certificates only later; the other {{n}} are the cases.

**What was found.** @fig:lastday shows the {{n}} cases, and above them the {{early:k}} last days that were cleared before, {{early.year:k}} of them more than a year ahead. Of the replacements in the [30 days]{.typed reason="parameter fixed in the plan"} after the day, {{day:kn}} came within the first [24 hours]{.typed reason="parameter fixed in the plan"}. In {{still}} of the cases ({{still:ci}}) the old certificate is still there.

## What to do {#advice}

We tested only the script; the prices are our judgement.

1. *Look now.* `last-days`, a small script beside this paper, lists the last day of every certificate in the `.pem`, `.crt`, `.cer` and `.cert` files that git tracks, with git, openssl and awk. Price: one command.
2. *Let a check fail early.* With `--fail 180` the script ends with an error when a certificate has fewer than [180 days]{.typed reason="parameter fixed in the plan"} left. Run it with the tests, and leave out with `--skip` what is meant to have run out. Mozilla has had such a "canary" since [2019]{.typed reason="a year of the calendar"}; it looks [three weeks]{.typed reason="number from the cited source"} ahead, at one certificate [@mozilla1435858]. In [2023]{.typed reason="a year of the calendar"} Debian's package checker was asked to flag certificates that can expire [@lohoff2023lintian]. Price: red builds while nothing is broken.
3. *Make the certificates when the tests run.* No date is left in the repository. Price: a tool in the tests and a little time.
4. *Give them a long life,* as Python was asked to do [@cpython107562]. Price: the date remains, and some programs refuse one that lasts many years.
5. *Fix the clock in the test.* Price: not every library lets its clock be set.

```{.shell}
# every last day, the earliest first
sh last-days
# ends with 1 if one is near
sh last-days --fail 180 --skip 'old/*'
# without the script: one file,
# and only its first certificate
openssl x509 -checkend 15552000 \
  -noout -in FILE
```

# What was known {#known}

People who build old software call it a time bomb or a time trap [@courtes2024traps; @guix56137]. Vila set a clock to June [2028]{.typed reason="a year of the calendar"}, built all of Debian, and found about [50]{.typed reason="number from the cited source"} with time bombs; his example is expired test certificates [@vila2024future]. Work on flaky tests has a class for the system time [@parry2021survey; @gruber2021python] but does not speak of expiry. A study of [151]{.typed reason="number from the cited source"} date and time bugs names certificates only in passing [@tiwari2025time].

On the web, renewal is measured. Of the certificates replaced there, [4.26%]{.typed reason="number from the cited source"} left a gap in [2020]{.typed reason="a year of the calendar"} [@bruhner2022changing]. Of [317 million]{.typed reason="number from the cited source"} that ended in May [2026]{.typed reason="a year of the calendar"}, [1.2%]{.typed reason="number from the cited source"} were renewed in the five days after, and most often a month before [@meller2026renewed]. We found no count of what projects do with the certificates in their tests. We searched on [25 December 2026]{.typed reason="day of the search"}, also under the old names above.

# How we measured {#method}

**Projects.** The [200]{.typed reason="parameter fixed in the plan"} most starred repositories of each of [20]{.typed reason="parameter fixed in the plan"} languages on GitHub, without forks and archived ones: {{frame}} in all. The {{pilot.inside}} of them used for a trial were left out. {{holding}} hold a `.pem`, `.crt`, `.cer` or `.cert` file under a path with a word for tests today, outside folders of other people's code. We read the history of {{studied}}; the {{toolarge}} with more than [100,000]{.typed reason="limit of size, see the changes from the plan"} files were left out.

**Certificates.** A certificate is known by its bytes. It is in place while any such file on the main branch holds it, so moving a file changes nothing. Of {{certs.all}} certificates {{certs}} are counted. Left out are {{out.path}} outside test paths, {{out.vendor}} in such folders, {{out.bundle}} in files with more than [ten]{.typed reason="parameter fixed in the plan"}, {{out.public}} from public authorities, {{out.pilot}} known from the trial and {{out.copy}} copies of an earlier project's. Another {{out.dead}} came in after their last day, as some tests need, and {{out.short}} had less than [30 days]{.typed reason="parameter fixed in the plan"} left.

**Replaced** means that the commit that took a certificate out put one with a later last day in, in the same file or for the same subject, new or held elsewhere before. Otherwise it was taken out. Time is that of the commit on the main branch.

**The step** is the number of replacements per [100]{.typed reason="unit in which shares are told"} open cases in the [30 days]{.typed reason="parameter fixed in the plan"} after the last moment, minus that of the [30 days]{.typed reason="parameter fixed in the plan"} before. The day was fixed when the certificate was made, so no release has a reason to fall on it. This is close to a jump at a cut-off in time [@hausman2017rdit], but each case has its own date. Intervals are [95%]{.typed reason="parameter fixed in the plan"} and come from drawing whole projects.

**The tool was tested first.** On made-up histories, with a step and without, it gave the planted answer. For all {{reader.same:k}} certificates of these projects that both could read, it reads the same last moment as `openssl`; {{reader.ours}} more were read only by the tool and {{reader.openssl}} only by `openssl`. A second program, by the same language model, opens each project as it stood at the last moment and [30 days]{.typed reason="parameter fixed in the plan"} later. It puts {{recount.same:kn}} cases in the same of three groups (gone before, in the month after, not by then), and does not test "replaced".

# Results {#results .results}

## The step {#step}

[Of the cases still open, {{rate.before:kn}} were replaced in the [30 days]{.typed reason="parameter fixed in the plan"} before the last moment and {{rate.after:kn}} in the [30 days]{.typed reason="parameter fixed in the plan"} after]{.claim holds="rate.after.v > rate.before.v"}. [That is {{jump.diff}} ({{jump.diff:ci}}) more per [100]{.typed reason="unit in which shares are told"}, or {{jump.ratio}} ({{jump.ratio:ci}}) times as many]{.claim holds="jump.diff.lo > 0 and jump.ratio.lo > 1"}. Without any one project it stays between {{loo.diff:lo}} and {{loo.diff:hi}}. The middle replacement of that month came after {{month.median}} days.

![](figures/choices.toml)

@fig:choices repeats the count in {{other.n}} other ways. The lowest interval end is {{other.lowest}}. The false dates matter most: there the step is gone.

**What the commits say.** "Expir" stands in the messages of {{says.after:kn}} replacing commits in the [30 days]{.typed reason="parameter fixed in the plan"} after, and in {{says.before:kn}} of those before. After the day {{fails.after:k}} messages also have a word for failing or breaking.

**What the new certificate buys:** {{bought}} years, in the middle case. Of the {{again:n}} projects that met one case only after the day, {{again:k}} did so again at another.

**Those that stay.** In {{still:kn}} cases the old certificate is still there. It may be forgotten, or no test compares it with the clock. [Of the {{still:k}}, {{copied}} are one project's copy of the release of another library]{.claim holds="copied.v > 0"}; without them {{own.still}} ({{own.still:ci}}) stay, and the step is {{own.diff}} ({{own.diff:ci}}).

## What became of each prediction {#predictions}

The plan fixed four predictions and what would refute each; a program judged them (@tab:predictions).

| Prediction | What came out | Answer |
|:------------------------------|:--------------------------|:-------------|
| [**P1.**]{.typed reason="name of a prediction"} Replacements jump at the last moment, by a factor above [2]{.typed reason="words of the plan"} | {{jump.ratio}} times ({{jump.ratio:ci}}) | [held]{.claim holds="p1.answer.v == 1"} |
| [**P2.**]{.typed reason="name of a prediction"} No such jump at two false dates | {{false.moved}} ({{false.moved:ci}}) and {{false.pretended}} ({{false.pretended:ci}}) per [100]{.typed reason="unit in which shares are told"} | [held]{.claim holds="p2.answer.v == 1"} |
| [**P3.**]{.typed reason="name of a prediction"} At least [1 in 3]{.typed reason="words of the plan"} are still there | {{still}} ({{still:ci}}) | [held]{.claim holds="p3.answer.v == 1"} |
| [**P4.**]{.typed reason="name of a prediction"} Replacing commits say "expir" more often after the day than before it | {{says.gap}} points more ({{says.gap:ci}}) | [not shown]{.claim holds="p4.answer.v == 0.5"} |

: The predictions and their answers {#tab:predictions note="Brackets: 95% interval, whole projects drawn."}

[P4]{.typed reason="name of a prediction"} could not be settled: only {{says.before:n}} replacements came before the day.

# The forecast {#forecast}

The forecast covers {{coming}} last days in {{coming.projects}} projects, all in [2027]{.typed reason="a year of the calendar"} or [2028]{.typed reason="a year of the calendar"}; {{fc.copied}} of them belong to the copied release. We forecast how many will be gone before the day, in the [180 days]{.typed reason="parameter fixed in the plan"} after it, or not by then (right half of @fig:lastday). The rule gives each project the leaning of a past one, drawn by lot. In {{fc.late.in:n}} past windows of two years, with what was known at the start of each, the number gone after the day lay inside its interval {{fc.late.in:k}} times, the number gone before it {{fc.before.in:k}} times. As the plan says, an interval that held fewer than nine in ten of the past windows was stretched until it did; so the one for "before" became {{fc.before.factor}} times as wide. The windows overlap, so the test is weak.

List and numbers were sealed on [25 December 2026]{.typed reason="date of the seal"}. From [1 July 2029]{.typed reason="parameter fixed in the plan"} on, score them with `python3 src/score.py`, which reads the same projects anew. If it has run before, first move the folders `work/score` and `work/clones` away, or it uses the old copies. Run earlier, it counts undecided cases as open.

# What these numbers do not say {#limits .limits}

- *That a test failed.* We ran none.
- *Anything about certificates that we cannot see:* made at run time, in key stores, in source code. Of {{audit.read}} projects drawn by lot from the {{audit.without}} with no such file today, {{audit.with_past}} once had counted ones, with {{audit.deadlines}} cases.
- *Anything about small projects:* these are the most starred ones.
- *Anything about other certificates.* [Those outside test paths show a step of only {{left.path}} ({{left.path:ci}}) per [100]{.typed reason="unit in which shares are told"}; in files with more than [ten]{.typed reason="parameter fixed in the plan"} it is {{left.bundle}} ({{left.bundle:ci}})]{.claim holds="left.path.hi < jump.diff.lo and left.bundle.v < jump.diff.lo"}.
- *Why.* A commit after the day may answer a failed test, a reminder or a report.

# Changes from the plan {#deviations .deviations}

**A repaired fault.** A review found that our program called a certificate "taken out" when a commit copied over it a later one that the project already held. The plan calls that replaced. With the repaired rule {{rate.before:kn}} instead of {{old.before:kn}} were replaced in the [30 days]{.typed reason="parameter fixed in the plan"} before and {{rate.after:kn}} instead of {{old.after:kn}} after, and the step is {{jump.diff}} instead of {{old.diff}}. No case, date or verdict changed. `data/certs.csv` is the sealed table with the fault; this paper reads `data/certs-corrected.csv`, which gives the same forecast.

**Other changes.** The {{toolarge}} largest projects were not read, because loading them would have taken hours. We decided it after a first look at results ([287]{.typed reason="a count in the log of the study"} of the {{studied}} projects), by a size known before. The forecast rule was stamped with the plan; the programs that apply it, judge and score came later, before that look. Added later: the second count, the step in what was left out, the last days cleared earlier and, after the review, the count without the copied release.

# What follows {#conclusion .conclusion}

[Of the test certificates still in place [90 days]{.typed reason="parameter fixed in the plan"} before their last day, hardly any were dealt with in time ({{anybefore:kn}} cases)]{.claim holds="anybefore.hi < 0.1"}. Many others had been cleared long before ({{early:kn}} last days). What is left goes mostly after the day, or stays. A check that fails early makes the day visible. [We measured files, not failing tests, in much-starred projects only, and saw only certificates kept as files.]{.limit}

# Statements {#statements .unnumbered}

**Data and code.** All are at https://github.com/gallowforge/the-day-the-tests-expire. Projects stand there by number, and the programs beside the data can turn a number back into a name. The list of coming last days by project is kept apart; nobody was contacted. `./make.py` rebuilds all pages. **Interests and funding:** none. **Time stamps.** Hashes of the plan, the list of repositories and the programs were sent to public time-stamp servers at [17:53]{.typed reason="a time in the log of the study"} UTC on [25 December 2026]{.typed reason="a time in the log of the study"}, those of the table, the forecast and the scoring program at [19:11]{.typed reason="a time in the log of the study"}. The first history was read minutes after the first stamp, before a public block held it: that the plan came first rests on our log alone. **Use of AI.** The author set the goals and the quality standard, directed and supervised the work through an agent harness, followed the runs and results throughout, and decided what was kept, changed or dropped. Language-model agents wrote code, ran the experiments, made labels and reviewed drafts, as stated in each section. Here Claude Opus 5.6 wrote the plan and the programs, ran them, searched and opened the sources, and wrote this text; no labels were made. Claude Sonnet 5.6 reviewed the draft: it counted the main numbers from the table with a program of its own and traced [20]{.typed reason="number from the report of the review"} cases from the source, with the same dates in each. The repairs after that were not reviewed again. As far as our records show, no person has read the programs line by line or compared each citation with its source.
