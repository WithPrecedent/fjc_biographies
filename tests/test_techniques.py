"""Tests for the cleaners, mungers, and savers of rosters, and amos's library."""

from __future__ import annotations

import pathlib

import amos
import pandas as pd
import pytest
from conftest import SERVICE, tables

import fjc_biographies

TECHNIQUES = {
    'reshape_by_judge': fjc_biographies.ReshapeByJudge,
    'reshape_by_appointment': fjc_biographies.ReshapeByAppointment,
    'filter_circuits': fjc_biographies.FilterCircuits,
    'filter_dates': fjc_biographies.FilterDates,
    'filter_level': fjc_biographies.FilterLevel,
    'add_name_variations': fjc_biographies.AddNameVariations,
    'parse_career': fjc_biographies.ParseCareer,
    'add_jcs': fjc_biographies.AddJcs,
    'add_mq': fjc_biographies.AddMq,
    'save_by_judge': fjc_biographies.SaveByJudge,
    'save_by_appointment': fjc_biographies.SaveByAppointment}


@pytest.fixture
def roster() -> pd.DataFrame:
    """Returns the roster of the invented judges, with a row for each appointment."""
    files = tables()
    return fjc_biographies.build_roster(
        files['service'], files['demographics'], files['career'])


@pytest.fixture
def judges(roster: pd.DataFrame) -> pd.DataFrame:
    """Returns the roster of the invented judges, with a row for each judge."""
    return fjc_biographies.ReshapeByJudge().shape(roster)


def test_library_names() -> None:
    for name, technique in TECHNIQUES.items():
        assert amos.library.borrow(name) is technique


def test_filter_circuits(roster: pd.DataFrame, judges: pd.DataFrame) -> None:
    cleaner = fjc_biographies.FilterCircuits()
    first = cleaner.clean(roster, circuits = 1)
    # The First Circuit's judges, and the district courts in its states.
    assert set(first['nid']) == {101, 102, 103, 106, 107}
    assert (first['circuit_num'] == 1).all()
    # Circuits can be named, and several at once.
    named = cleaner.clean(roster, circuits = ['First Circuit', 'd.c.', 'federal'])
    assert set(named['nid']) == {101, 102, 103, 106, 107, 113}
    assert set(cleaner.clean(roster, circuits = '9')['nid']) == {104, 105}
    # A judge with any appointment in the circuits keeps every appointment.
    by_judge = cleaner.clean(judges, circuits = 'eleventh')
    assert list(by_judge['nid']) == [108]
    assert by_judge['court_1'].iloc[0].endswith('Fifth Circuit')
    # Without circuits, nothing is removed.
    assert len(cleaner.clean(roster)) == len(roster)
    with pytest.raises(ValueError, match = 'not a circuit'):
        cleaner.clean(roster, circuits = 14)
    with pytest.raises(ValueError, match = 'not a circuit'):
        cleaner.clean(roster, circuits = 'Twelfth')


def test_filter_dates(roster: pd.DataFrame, judges: pd.DataFrame) -> None:
    cleaner = fjc_biographies.FilterDates()
    # Every judge on the bench at some time in 1990: Woods (in senior status
    # only since 2015), Stone (district court), Fields, and Poser.
    in_1990 = cleaner.clean(roster, start = 1990, end = 1990)
    assert set(in_1990['nid']) == {106, 107, 108, 110}
    assert set(in_1990.loc[in_1990['nid'] == 107, 'sequence']) == {1}
    # Senior service counts unless only active service is wanted.
    assert 106 in set(cleaner.clean(roster, start = '2016-01-01')['nid'])
    active = cleaner.clean(roster, start = '2016-01-01', active_only = True)
    assert 106 not in set(active['nid'])
    # Stone took senior status in 2001.
    assert 107 not in set(cleaner.clean(roster, start = 2002, active_only = True)['nid'])
    # A range with one end, and dates as text.
    early = cleaner.clean(roster, end = '1801-12-31')
    assert list(early['nid']) == [112]
    # A judge on the bench in the range keeps every appointment.
    stone = cleaner.clean(judges, start = 1991, end = 1991)
    assert 107 in set(stone['nid'])
    with pytest.raises(ValueError, match = 'after the end'):
        cleaner.clean(roster, start = 2000, end = 1990)
    with pytest.raises(ValueError, match = 'not a date'):
        cleaner.clean(roster, start = 'someday')


def test_filter_level(roster: pd.DataFrame, judges: pd.DataFrame) -> None:
    cleaner = fjc_biographies.FilterLevel()
    district = cleaner.clean(roster, levels = 'district')
    assert set(district['nid']) == {106, 107, 109}
    assert set(cleaner.clean(roster, levels = 'Supreme')['nid']) == {112}
    both = cleaner.clean(roster, levels = ['supreme', 'district'])
    assert set(both['nid']) == {106, 107, 109, 112}
    circuit = cleaner.clean(roster, levels = 'circuit')
    assert len(circuit) == sum(row[3] == 'U.S. Court of Appeals' for row in SERVICE)
    assert cleaner.clean(roster, levels = 'other').empty
    # A judge with a district appointment keeps the others.
    by_judge = cleaner.clean(judges, levels = 'district')
    assert by_judge.loc[by_judge['nid'] == 107, 'court_2'].iloc[0].endswith('First Circuit')
    with pytest.raises(ValueError, match = 'Article III'):
        cleaner.clean(roster, levels = 'bankruptcy')
    with pytest.raises(ValueError, match = 'not a level'):
        cleaner.clean(roster, levels = 'state')


def test_filters_in_a_dataset(roster: pd.DataFrame) -> None:
    dataset = amos.Dataset.create(roster)
    fjc_biographies.FilterLevel().apply(dataset, levels = 'circuit')
    fjc_biographies.FilterCircuits().apply(dataset, circuits = 1)
    assert set(dataset.data['nid']) == {101, 102, 103, 107}
    assert dataset.history[-1]['rows'] == [
        sum(row[3] == 'U.S. Court of Appeals' for row in SERVICE), 4]


def test_save_by_judge(roster: pd.DataFrame, tmp_path: pathlib.Path) -> None:
    dataset = amos.Dataset.create(roster)
    fjc_biographies.SaveByJudge().apply(dataset, folder = tmp_path)
    path = tmp_path / 'judge_roster.csv'
    assert dataset.history[-1]['files'] == [str(path)]
    # Only the table is saved, with a row for each judge.
    assert [p.name for p in tmp_path.iterdir()] == ['judge_roster.csv']
    saved = pd.read_csv(path, encoding = 'utf-8')
    assert saved['nid'].is_unique and len(saved) == len({row[0] for row in SERVICE})
    assert saved.loc[saved['nid'] == 101, 'start_date_1'].iloc[0] == '1995-03-17'
    # The dataset is not changed.
    assert len(dataset.data) == len(roster)
    fjc_biographies.SaveByJudge().apply(dataset, folder = tmp_path, file_name = 'other')
    assert (tmp_path / 'other.csv').is_file()


def test_save_by_appointment(judges: pd.DataFrame, tmp_path: pathlib.Path) -> None:
    dataset = amos.Dataset.create(judges)
    fjc_biographies.SaveByAppointment().apply(dataset, folder = tmp_path)
    saved = pd.read_csv(tmp_path / 'judge_appointment_roster.csv')
    assert len(saved) == len(SERVICE)
    assert 'court' in saved.columns and 'appointments' not in saved.columns
    assert dataset.data['nid'].is_unique


def test_workflow(tmp_path: pathlib.Path) -> None:
    # The techniques can be chained on one dataset, as a workflow would.
    files = tables()
    dataset = amos.Dataset.create(fjc_biographies.build_roster(
        files['service'], files['demographics'], files['career']))
    for technique, parameters in (
        (fjc_biographies.ParseCareer(), {}),
        (fjc_biographies.AddNameVariations(), {}),
        (fjc_biographies.FilterLevel(), {'levels': 'circuit'}),
        (fjc_biographies.ReshapeByJudge(), {}),
        (fjc_biographies.SaveByJudge(), {'folder': tmp_path})):
        dataset = technique.apply(dataset, **parameters)
    data = dataset.data
    assert {'prosecutor', 'name_first_last', 'court_1'} <= set(data.columns)
    assert data['nid'].is_unique
    assert (tmp_path / 'judge_roster.csv').is_file()
