"""Downloads and parses the FJC Biographical Directory of Article III Federal Judges

The functions download and parse the FJC's files and build a roster of
judges. The classes are `amos` techniques that shape, select, add to, and
save the roster, which a settings file of `amos` can name in its workflow
(such as "filter_circuits" or "save_by_judge").

Contents:
    AddJcs: adds each appointment's Judicial Common Space score.
    AddMq: adds the Martin-Quinn scores of each appointment to the Supreme
        Court.
    AddNameVariations: adds a column for each way of writing judges' names.
    FilterCircuits: keeps the appointments to courts of one or more
        circuits.
    FilterDates: keeps the appointments of judges who were on the bench
        during a range of dates.
    FilterLevel: keeps the appointments to courts at one or more levels.
    ParseCareer: makes fields from each judge's professional career.
    ReshapeByAppointment: gives a roster a row for each appointment.
    ReshapeByJudge: gives a roster a row for each judge.
    SaveByAppointment: saves a roster with a row for each appointment.
    SaveByJudge: saves a roster with a row for each judge.
    add_jcs: adds each appointment's Judicial Common Space score.
    add_martin_quinn: adds the Martin-Quinn scores of each appointment to the
        Supreme Court.
    build_roster: makes a table with a row for each court that each judge
        has served on.
    data_folder: returns the folder for the downloaded and exported files.
    download: downloads the FJC's files.
    export: saves a table as a CSV file.
    jcs_scores: returns each appointment's Judicial Common Space score.
    load: returns the tidy table of one of the FJC's files.
    load_all: returns the tidy tables of all of the FJC's files.
    martin_quinn_terms: returns each justice's Martin-Quinn score in each
        term.
    mq_scores: returns the Martin-Quinn scores of each appointment to the
        Supreme Court.
    name_permutations: returns each way of writing a judge's name.
    read: returns the tidy table of a CSV file of the directory.
    run: downloads, parses, and exports the FJC's files.
    tidy: returns a table of the directory that is easy to use.

"""

from __future__ import annotations

from .careers import ParseCareer
from .cleaners import FilterCircuits, FilterDates, FilterLevel
from .downloader import data_folder, download
from .main import export, run
from .mergers import AddJcs, AddMq
from .mungers import AddNameVariations
from .names import permutations as name_permutations
from .parser import build_roster, load, load_all, read, tidy
from .savers import SaveByAppointment, SaveByJudge
from .scores import (
    add_jcs,
    add_martin_quinn,
    jcs_scores,
    martin_quinn_terms,
    mq_scores,
)
from .shapers import ReshapeByAppointment, ReshapeByJudge

__version__ = '0.2.0'

__author__: str = 'Corey Rayburn Yung'

__all__: list[str] = [
    'AddJcs', 'AddMq', 'AddNameVariations', 'FilterCircuits', 'FilterDates',
    'FilterLevel', 'ParseCareer', 'ReshapeByAppointment', 'ReshapeByJudge',
    'SaveByAppointment', 'SaveByJudge', 'add_jcs', 'add_martin_quinn',
    'build_roster', 'data_folder', 'download', 'export', 'jcs_scores', 'load',
    'load_all', 'martin_quinn_terms', 'mq_scores', 'name_permutations',
    'read', 'run', 'tidy']
