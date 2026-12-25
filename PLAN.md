# Plan: the day the tests expire (fixed 25 December 2026, before any history of the counted sample was read)

**Question.** When a test certificate in an open-source project runs out, had somebody replaced it before, or only after?

**Seen before, not counted.** The trial: the 40 projects in `data/pilot.csv`, 35 of them with full histories. There, 29 of 93 deadlines were met in the first 30 days
after, 11 in the 90 days before. They are left out of the sample, and so is every certificate that also occurs in them. Of the counted sample only the lists of file names were read.

**Population.** The 200 most starred public, not archived, not forked repositories of each of 20 languages in GitHub's search (`data/frame.csv`, 4,000), minus the trial.
Studied: those with at least one file `.pem .crt .cer .cert` today under a path with a word for tests (`src/paths.py`), outside folders for other people's code.

**Certificates.** Told by the SHA-256 of their bytes, on the main branch, first parents only, in commit time (committer date), to 25 December 2026 00:00 UTC. A certificate is
gone when no such file holds it any more and it does not return within 30 days. Left out, by these properties and counted: outside test paths; vendored; in files with more than
ten certificates; issued by a public authority (carries a signed certificate timestamp, or a web address for revocation or issuer outside reserved names); copies of an earlier
project's; run out, or with less than 30 days left, when they came in.
*Replaced*: the commit that took it out put in, in the same file or for the same subject, one with a later last day. Otherwise *removed*, *swapped* or *moved*.
**Deadline** (the unit): one project and one calendar day on which certificates of it run out, whatever their number. It is over when half of them are gone.

**Main group.** Deadlines with certificates in place 90 days ahead, and at least 30 days of data after.
**Measures.** (1) Share of deadlines replaced before, in the first 30 days after, later, taken out, and still there. (2) The jump: replacements per 100 open deadlines in the 30
days from the last moment on, minus the same for the 30 days before; also as a ratio. Intervals: 95%, 4,000 draws of whole projects.
**Size.** About 350 projects expected. With 150 deadlines and a design effect of 2, a share near 40% is known to within 11 points. Under 60 deadlines the result is called weak.

**Predictions.**
P1. Replacements jump at the last moment, to more than twice as many. *Wrong if* the interval of the difference includes 0; missed its mark if the ratio is under 2.
P2. There is no such jump at false dates: the last moment moved 183 days back, and, for certificates with more than two years, a pretended last moment one year after they came in.
*Wrong if* either interval lies wholly above 0.
P3. At least a third of the deadlines are never met: the certificate is still there. *Wrong if* the interval lies below a third; missed its mark if only the share does.
P4. The commit that replaces says "expir" more often after the last moment (first 30 days) than before it (90 days). *Wrong if* the share is not higher; not shown if the interval of the difference includes 0.

**Sensitivity.** Author date instead of commit date; each project counted once; windows of 7, 14, 60, 90 days; 30 and 180 days ahead; first certificate gone instead of half; copies kept;
at least 180 days left on arrival; any end instead of replacement; projects with commits in the year before; one project left out at a time.
**Who is missing.** Projects that no longer hold any such file: a random 200 of the frame without one today are read in full, and what is found there is reported.

**Forecast.** Target: deadlines in place today with a last day in 2027 or 2028. Fates: *before*; *late* (gone in the 180 days after); *still there* 180 days after. Rule: `forecast()` in
`src/measure.py`, fed with all closed two-year windows of the past. Tested by forecasting each window that began 2014 to 2024 from what was known at its start. The published
interval is the 95% interval, its distance from the middle multiplied by the smallest factor (never under 1) with which nine in ten of these windows are inside. The list, the numbers
and the scoring command are stamped today. To be scored on 1 July 2029.

**Not claimed.** That a test failed. We run nothing. The text of commit messages is searched for fixed words and counted as such.
