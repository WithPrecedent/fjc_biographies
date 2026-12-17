"""Tests for exporting the FJC's files and the command line."""

from __future__ import annotations

import pathlib
import warnings

import pandas as pd
from conftest import SERVICE, tables

import fjc_biographies
from fjc_biographies import __main__ as cli

# Where the tests save the roster of the invented judges in both formats, to
# be looked at. The folder is not in the repository (see ".gitignore").
OUTPUT = pathlib.Path(__file__).parent / 'output'


def test_save_both_formats(tmp_path: pathlib.Path) -> None:
    files = tables()
    roster = fjc_biographies.build_roster(
        files['service'], files['demographics'], files['career'])
    formats = {
        'judge_appointment_roster.csv': roster,
        'judge_roster.csv': fjc_biographies.ReshapeByJudge().shape(roster)}
    saved = {
        name: pd.read_csv(fjc_biographies.export(table, tmp_path / name))
        for name, table in formats.items()}
    assert len(saved['judge_appointment_roster.csv']) == len(SERVICE)
    assert saved['judge_roster.csv']['nid'].is_unique
    # The career text is kept in both files, with its line breaks.
    for table in saved.values():
        lynch = table.loc[table['nid'] == 101, 'career'].iloc[0]
        assert lynch.splitlines()[1].startswith('Assistant attorney general')
    # A file that is open in a spreadsheet (which locks it on Windows) is
    # not replaced, which is not a failure of the package.
    for name, table in formats.items():
        try:
            fjc_biographies.export(table, OUTPUT / name)
        except PermissionError:
            warnings.warn(
                f'{OUTPUT / name} was not replaced because it is open in '
                f'another program, such as Excel: close it and run the tests '
                f'again to see the latest version',
                stacklevel = 1)


def test_version() -> None:
    assert fjc_biographies.__version__ == '0.2.0'


def test_run(requests: list[str], data_folder: pathlib.Path) -> None:
    paths = fjc_biographies.run()
    assert list(paths) == [
        'demographics', 'service', 'other_service', 'education', 'career',
        'other_nominations', 'judge_appointment_roster', 'judge_roster']
    assert paths['judge_appointment_roster'] == data_folder / 'judge_appointment_roster.csv'
    roster = pd.read_csv(paths['judge_appointment_roster'])
    assert len(roster) == len(SERVICE)
    by_judge = pd.read_csv(paths['judge_roster'])
    assert len(by_judge) == len({row[0] for row in SERVICE})
    assert by_judge.loc[by_judge['nid'] == 107, 'court_2'].iloc[0].endswith('First Circuit')
    # Dates are written without times.
    assert roster.loc[0, 'start_date'] == '1995-03-17'
    service = pd.read_csv(paths['service'])
    assert service.loc[0, 'commission_date'] == '1995-03-17'
    assert len(requests) == 6
    fjc_biographies.run(update = True)
    assert len(requests) == 12


def test_cli(requests: list[str], tmp_path: pathlib.Path) -> None:
    cli.main(['--data-folder', str(tmp_path)])
    assert (tmp_path / 'judge_appointment_roster.csv').is_file()
    assert (tmp_path / 'judge_roster.csv').is_file()
    assert len(requests) == 6
    cli.main(['--data-folder', str(tmp_path), '--download-only', '--update'])
    assert len(requests) == 12


def test_cli_download_only(requests: list[str], data_folder: pathlib.Path) -> None:
    cli.main(['--download-only'])
    assert len(requests) == 6
    assert not (data_folder / 'judge_roster.csv').exists()
    assert (data_folder / 'raw' / 'demographics.csv').is_file()


def test_cli_names_and_rules(requests: list[str], tmp_path: pathlib.Path) -> None:
    rules = tmp_path / 'careers.csv'
    rules.write_text(
        'target,variable,kind,pattern\n'
        'career,clerk,flag,clerk\n', encoding = 'utf-8')
    cli.main(['--data-folder', str(tmp_path), '--names', '--rules', str(rules)])
    roster = pd.read_csv(tmp_path / 'judge_appointment_roster.csv')
    assert 'name_first_last' in roster.columns
    assert 'clerk' in roster.columns and 'prosecutor' not in roster.columns
    # Without them, the built-in rules are used and there are no names.
    cli.main(['--data-folder', str(tmp_path)])
    roster = pd.read_csv(tmp_path / 'judge_appointment_roster.csv')
    assert 'prosecutor' in roster.columns and 'name_first_last' not in roster.columns
