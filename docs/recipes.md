# Recipes

Each recipe starts from a roster as an amos dataset:

```python
import amos
import fjc_biographies

tables = fjc_biographies.load_all()
roster = fjc_biographies.build_roster(
    tables['service'], tables['demographics'], tables['career'])
dataset = amos.Dataset.create(roster)
```

## The active judges of a circuit on a day

```python
fjc_biographies.FilterLevel().apply(dataset, levels = 'circuit')
fjc_biographies.FilterCircuits().apply(dataset, circuits = 'd.c.')
fjc_biographies.FilterDates().apply(
    dataset, start = '2020-01-01', end = '2020-01-01', active_only = True)
```

## Every district judge of a circuit's states, one row each

```python
fjc_biographies.FilterLevel().apply(dataset, levels = 'district')
fjc_biographies.FilterCircuits().apply(dataset, circuits = 10)
fjc_biographies.ReshapeByJudge().apply(dataset)
```

## Former prosecutors on the Supreme Court, with their scores

```python
fjc_biographies.ParseCareer().apply(dataset)
fjc_biographies.FilterLevel().apply(dataset, levels = 'supreme')
amos.cleaners.FilterRows().apply(dataset, prosecutor = True)
fjc_biographies.AddMq().apply(dataset)
```

## A roster for matching names in opinions

```python
fjc_biographies.AddNameVariations().apply(dataset)
fjc_biographies.FilterDates().apply(dataset, start = 1950)
fjc_biographies.SaveByJudge().apply(dataset, file_name = 'judges_since_1950')
```

## Published Judicial Common Space scores, saved both ways

```ini
[general]
seed = 43

[scores_project]
scores_workers = wrangler

[wrangler]
techniques = filter_level, add_jcs, save_by_appointment, save_by_judge

[filter_level_parameters]
levels = circuit, district

[add_jcs_parameters]
source = published
```
