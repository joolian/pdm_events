import pandas as pd
import numpy as np
from pathlib import Path


class Members:
    def __init__(self, path):
        self._path = path
        self._load()
        self._parse()

    def _load(self):
        """
        Loads the members from a csv file

        :raises: Exception: if the members file is not found.
        """
        try:
            self._members = pd.read_csv(self._path)
        except FileNotFoundError as e:
            raise Exception(f'Error: cannot find {self._path.name} at {self._path}')

    def _parse(self):
        self._members['dancer'] = self._members['status'].str.contains('D')
        self._members['musician'] = self._members['status'].str.contains('M')
        self._members['musician_dancer'] = (
                (self._members['dancer'] == True) &
                (self._members['musician'] == True)
        )
        self._members.to_csv('members.csv')

    @property
    def df(self):
        return self._members

# def dancer_names(r):
#     return current.loc[
#         (current['title'] == r['title'])
#         & (current['dancing'] == True),
#         'user_name'].to_list()


class Events:
    def __init__(self, path, members):
        self._path = path
        self._members = members
        self._load()
        self._clean()
        self._add_members()

    def _load(self):
        """
        Loads the events from a csv file

        :raises: Exception: if the events file is not found.
        """
        try:
            self._events = pd.read_csv(self._path)
        except FileNotFoundError as e:
            raise Exception(f'Error: cannot find {self._path.name} at {self._path}')

    def _clean(self):
        self._events = (self._events
                        .rename(columns={'Member': 'user_name'})
                        .rename(columns=str.lower)
                        .drop(self._events[self._events.Status == 'N'].index)
        )

    def _add_members(self):
        self._events = self._events.merge(
            right=self._members[['user_name', 'dancer', 'musician', 'musician_dancer']],
            how='left',
            left_on='user_name',
            right_on='user_name'
        )
        self._events['dancing'] = (
                    (self._events['dancer'] == True) &
                    (self._events['musician'] == False) &
                    (self._events['available'] == 'Y')
            )
        self._events['playing'] = (
                    (self._events['musician'] == True) &
                    (self._events['available'] == 'Y')
            )
        self._events['playing_dancing'] = (
                    (self._events['musician_dancer'] == True) &
                    (self._events['available'] == 'Y')
            )

    @property
    def df(self):
        return self._events


if __name__ == "__main__":
    data_path = Path(__file__).parent / 'data'
    results_path = Path(__file__).parent / 'results'
    events_csv = data_path / 'dates2-4.csv'
    members_csv = data_path / 'pdm_active_members.csv'
    members = Members(path=members_csv)
    events = Events(path=events_csv, members=members.df)
    events.df.to_csv(results_path / 'events.csv')

    # current.to_csv(Path(__file__).parent / Path('current.csv'))
    # event_summary = current.groupby('title').agg({
    #     'playing': ['sum'],
    #     'dancing': 'sum',
    #     'playing_dancing': 'sum'
    #     })
    # dancers = current.loc[
    #     (current['title'] == 'Madder Mill Molly, Southbank London')
    #     & (current['dancing'] == True),
    #     'user_name'].to_list()
    # print(dancers)
