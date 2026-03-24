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


class Events:
    def __init__(self, path, members):
        self._path = path
        self._members = members
        self._events = pd.DataFrame()
        self._report = pd.DataFrame()
        self._load()
        self._clean()
        self._get_events_description()
        self._add_members()
        self._get_event_member_status()
        self._summarise()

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
        self._events['undecided'] = (
                (self._events['dancer'] == True) &
                (self._events['musician'] == False) &
                (self._events['available'] == 'U')
        )

    def _get_events_description(self):
        self._events_description = self._events.drop_duplicates(subset=['title'])
        self._events_description = self._events_description[['date', 'title', 'deadline', 'status']]

    def _summarise(self):
        self._report = self._events.groupby('title').agg(
            number_playing=('playing', 'sum'),
            number_dancing=('dancing', 'sum'),
            number_playing_dancing=('playing_dancing', 'sum'),
            number_undecided=('undecided', 'sum')
        )
        self._report = self._report.merge(
            right=self._event_member_status,
            how='left',
            left_on='title',
            right_on='title'
        )
        self._report = self._events_description.merge(
            right=self._report,
            how='left',
            left_on='title',
            right_on='title'
        )


    def _categorise_members(self, category, title):
        result = self._events.loc[
            (self._events['title'] == title)
            & (self._events[category] == True),
            'user_name'].sort_values().to_list()
        return ', '.join(result)

    def _get_event_member_status(self):
        status_cols = ['dancing', 'playing', 'playing_dancing', 'undecided']
        # event_titles = self._events['title'].unique().tolist()
        event_titles = self._events_description['title'].tolist()
        self._event_member_status = pd.DataFrame(
            [[self._categorise_members(category, title) for category in status_cols]
             for title in event_titles],
            columns=status_cols
        )
        self._event_member_status.insert(loc=0, column='title', value=event_titles)
        self._event_member_status.to_csv('event_member_status.csv')

    @property
    def df(self):
        return self._events

    @property
    def report(self):
        return self._report


if __name__ == "__main__":
    data_path = Path(__file__).parent / 'data'
    results_path = Path(__file__).parent / 'results'
    events_csv = data_path / 'dates2-4.csv'
    members_csv = data_path / 'pdm_active_members.csv'
    members = Members(path=members_csv)
    events = Events(path=events_csv, members=members.df)
    # print(events.report)
    print(events.df)
    events.df.to_csv(results_path / 'events.csv')
    events.report.to_csv(results_path / 'report.csv')
