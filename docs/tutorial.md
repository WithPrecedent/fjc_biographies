# Tutorial

This tutorial builds a roster of federal judges, chooses some of them, adds
fields from their careers, and saves the roster in both of its forms.

## Download the directory and build the roster

`load_all` downloads the six files of the FJC's Biographical Directory of
Article III Federal Judges (the first time, or again with `update = True`)
and returns a tidy table of each. `build_roster` combines three of them into
a roster with a row for each appointment: each court that each judge has
served on.

```python
import fjc_biographies

tables = fjc_biographies.load_all()
roster = fjc_biographies.build_roster(
    tables['service'], tables['demographics'], tables['career'])
```

The roster has the judge's name and its parts, the court and its circuit,
the dates and years of service and senior status, the appointing
president's party, the ABA rating, the share of senators who voted to
confirm, whether it was a recess appointment, the judge's gender and race,
and `career`, the judge's professional career with each position on its own
line.

## Apply the techniques

The rest of the work is done by techniques of
[amos](https://github.com/WithPrecedent/amos). Each works on an
`amos.Dataset`, which keeps a history of what was done to it:

```python
import amos

dataset = amos.Dataset.create(roster)
fjc_biographies.ParseCareer().apply(dataset)
fjc_biographies.AddNameVariations().apply(dataset)
fjc_biographies.FilterLevel().apply(dataset, levels = 'circuit')
fjc_biographies.FilterCircuits().apply(dataset, circuits = ['first', 'second'])
fjc_biographies.FilterDates().apply(dataset, start = 2000, end = 2010)
```

`ParseCareer` adds a flag for each kind of position (`prosecutor`,
`law_clerk`, and so on). `AddNameVariations` adds a column for each way of
writing the judge's name. The filters keep the appointments to the courts
of appeals of the First and Second Circuits of judges who were on the bench
at any time from 2000 through 2010.

## Reshape and save

`ReshapeByJudge` gives the roster a row for each judge, with each
appointment's columns numbered (`court_1`, `court_2`, ...), and
`ReshapeByAppointment` undoes it. The savers reshape a copy of the roster
themselves, so either can come after either form:

```python
fjc_biographies.SaveByAppointment().apply(dataset, folder = 'output')
fjc_biographies.SaveByJudge().apply(dataset, folder = 'output')
```

They save `judge_appointment_roster.csv` and `judge_roster.csv` in the
folder "output" of the workspace.

## Do it all in a settings file

The same work can be described in an amos settings file, which names the
techniques in order and gives their parameters:

```ini
[general]
seed = 43

[roster_project]
roster_workers = wrangler

[wrangler]
techniques = parse_career, add_name_variations, filter_level, filter_circuits, filter_dates, save_by_appointment, save_by_judge

[filter_level_parameters]
levels = circuit

[filter_circuits_parameters]
circuits = first, second

[filter_dates_parameters]
start = 2000
end = 2010
```

```python
project = amos.Project.create('roster.ini', item = roster)
```

The files are saved in the interim folder of the project's workspace (see
the [amos documentation](https://WithPrecedent.github.io/amos)), and
`project.result` is the finished dataset.

## From the command line

Without amos, `fjc-biographies` downloads the files and exports the tidy
tables and the whole roster in both forms, with the fields of judges'
careers:

```sh
fjc-biographies --names
```
