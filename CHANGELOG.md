# Changelog

All notable changes to this project will be documented in this file.

<!-- insertion marker -->

## 0.2.0

* Builds `fjc-biographies` on [amos](https://github.com/WithPrecedent/amos)
  (0.11.2 or later, without its optional extras) and adds amos techniques for
  rosters, which a settings file can name: `parse_career`, `filter_circuits`,
  `filter_dates`, `filter_level`, `add_name_variations`, `add_jcs`, `add_mq`,
  `reshape_by_appointment`, `reshape_by_judge`, `save_by_appointment`, and
  `save_by_judge`.
* `add_jcs` (the technique and the function) can use the published Judicial
  Common Space scores (and Boyd's for district judges) where there are any,
  with `jcs_source` saying which each score is (`--jcs published`).
  `jcs_scores` and `mq_scores` return the tables of scores.
* Codes careers with amos's rulebooks (`ParseCareer`) in place of
  fjc-biographies' own, so `Rulebook`, `code_careers`, the `rules` module,
  and `build_roster`'s `rulebook` are removed. The built-in rulebook is
  renamed from "judges" (`instructions/judges.csv`) to "employment"
  (`instructions/employment.csv`). `--rulebook` is now `--rules`.
* The ways of writing judges' names are optional (`AddNameVariations`,
  `--names`), so `build_roster` no longer adds them.
* `roster_by_judge` is replaced by `ReshapeByJudge`, and
  `ReshapeByAppointment` undoes it.
* The roster files are renamed `judge_appointment_roster.csv` (was
  `roster_by_appointment.csv`) and `judge_roster.csv` (was
  `roster_by_judge.csv`), and `run` returns them by those names.
* Updates to the latest snickerdoodle template: tests on Python 3.15, and
  API documentation of only the public objects, each under the name that
  users import it by.
* Drops the "Similar Projects" and "Acknowledgments" sections of the README
  and adds a table of the techniques.

## 0.1.0

* Exports the roster in two formats: by appointment
  (`roster_by_appointment.csv`, which was `roster.csv`) and by judge
  (`roster_by_judge.csv`, made by `roster_by_judge`), and `run` returns them
  as "roster_by_appointment" and "roster_by_judge".
* Keeps each judge's professional career in the roster as `career`, one
  position per line, beside the fields made from it.
* Writes each judge's name in twelve ways for matching (`name_first_middle_last`
  and the rest), with the FJC's bracketed letters removed or replaced by a
  period.
* Adds the FJC's `sequence` of each appointment to the roster.
* Adds optional Judicial Common Space scores (`add_jcs`, `--jcs`), computed
  by judicial-common-space (0.1.0 or later, from PyPI), and the justices'
  Martin-Quinn scores (`add_martin_quinn`, `martin_quinn_terms`,
  `--martin-quinn`).
* The tests save the roster of their invented judges in both formats in
  `tests/output`, to be looked at.
* Adds a citation file and a BibTeX citation in the README.

## 0.0.1

* Downloads the six files of the FJC's Biographical Directory of Article III
  Federal Judges, parses them into tidy tables, and builds a roster of each
  judge's service on each court (taken from `courtpy.judges.build_roster`).
* Makes fields from judges' professional careers with courtpy's rules
  engine and its "judges" rulebook (`instructions/judges.csv`), or a
  rulebook of the user's own (`rulebook` and `--rulebook`).
* Adds the `fjc-biographies` command.
