# Advanced User Guide

## Your own rules for careers

`ParseCareer` applies a rulebook of regular expressions to each judge's
career. The built-in rulebook is
[`instructions/employment.csv`](https://github.com/WithPrecedent/fjc_biographies/blob/main/src/fjc_biographies/instructions/employment.csv).
It is a rulebook of amos (see `amos.parsers.ParseAll` for its columns and
kinds of rules), so it can be copied and changed in a spreadsheet. For
example, these rules count the positions of each judge's career and label
the first kind of position found:

```csv
target,variable,kind,pattern,value,ignorecase,dotall,note
career,positions,count,\d{4}-\d{4},,FALSE,FALSE,
career,kind,label,clerk,clerk,TRUE,FALSE,
career,kind,label,attorney,lawyer,TRUE,FALSE,
```

Name the file as the `rules` of `parse_career`:

```python
fjc_biographies.ParseCareer().apply(dataset, rules = 'my_careers.csv')
```

```ini
[parse_career_parameters]
rules = my_careers.csv
```

or `fjc-biographies --rules my_careers.csv`. Each position of the career is
on its own line, so a pattern that must fit within one position uses ".",
which does not match a line break.

## Ideology scores

`add_jcs` adds each appointment's Judicial Common Space score. Its `source`
chooses the scores:

| Source | Scores |
| --- | --- |
| `computed` | Computed by [judicial-common-space](https://github.com/WithPrecedent/judicial_common_space) from the FJC's files and Voteview's NOMINATE scores. This is the default. |
| `published` | The published scores where there are any: those of Epstein, Martin, Segal, and Westerland for judges of the courts of appeals and justices, and Boyd's for district judges. Every other appointment keeps its computed score, and `jcs_source` says which each is. |
| a file or table | Any table with `nid`, `sequence`, and `jcs`. |

`add_mq` adds the Martin-Quinn scores of each appointment to the Supreme
Court. The Martin-Quinn website sometimes refuses automated requests; then
save `justices.csv` from [its page](https://mqscores.wustl.edu/measures.php)
in a browser and pass its path as `martin_quinn`.

Both match the scores to the roster's appointments by `nid` and `sequence`
(with `amos.mergers.MergeKeys`), so they take its other parameters too, such
as `prefix` and `indicator`. A roster with a row for each judge gets a
numbered score for each appointment (`jcs_1`, `jcs_2`, ...).

The same scores are available without amos:

```python
roster = fjc_biographies.add_jcs(roster, published = True)
roster = fjc_biographies.add_martin_quinn(roster)
scores = fjc_biographies.jcs_scores()
terms = fjc_biographies.martin_quinn_terms()
```

## What the filters keep

| Filter | Keeps |
| --- | --- |
| `filter_circuits` | Appointments to courts of the `circuits`: courts of appeals by their own circuit, and district courts by the circuit of their state now. The Supreme Court and the other courts are in no circuit. |
| `filter_dates` | Appointments whose service overlaps the range from `start` to `end`. A year as `start` is its first day, and as `end` its last. With `active_only`, service ends when the judge took senior status. |
| `filter_level` | Appointments to courts at the `levels`. "circuit" includes the U.S. Circuit Courts of 1801-1802 and 1869-1911, which came before the courts of appeals. |

On a roster with a row for each judge, each filter keeps the judges with any
appointment that it would keep, with all of their appointments. To keep
only the appointments, filter the roster with a row for each appointment and
reshape it afterward.

## Saving

`save_by_judge` and `save_by_appointment` build on amos's `save_data`, but
save only the roster as a CSV file (in UTF-8, with dates as "YYYY-MM-DD"),
not the whole dataset. `file_name` names another file, and `folder` another
folder: one of the workspace's folders ("input", "interim", or "output"), a
folder in the workspace, or an absolute path.
