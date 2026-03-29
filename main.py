import pandas as pd
from pathlib import Path
import datetime
import xlsxwriter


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
        self._events_description = pd.DataFrame()
        self._report = pd.DataFrame()
        self._load()
        self._clean()
        self.get_event_descriptions()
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
            ((self._events['dancer'] == True) |
                (self._events['musician'] == True)) &
                (self._events['available'] == 'U')
        )

        self._events['declined'] = (
                ((self._events['dancer'] == True) |
                 (self._events['musician'] == True)) &
                (self._events['available'] == 'N')
        )

    def get_event_descriptions(self):
        self._events_description = self._events.drop_duplicates(subset=['title'])
        self._events_description = self._events_description[['date', 'title', 'deadline', 'status']]

    def _summarise(self):
        self._report = self._events.groupby('title').agg(
            number_playing=('playing', 'sum'),
            number_dancing=('dancing', 'sum'),
            number_playing_dancing=('playing_dancing', 'sum'),
            number_undecided=('undecided', 'sum'),
            number_declined=('declined', 'sum')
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
        status_cols = ['dancing', 'playing', 'playing_dancing', 'undecided', 'declined']
        event_titles = self._events_description['title'].tolist()
        self._event_member_status = pd.DataFrame(
            [[self._categorise_members(category, title) for category in status_cols]
             for title in event_titles],
            columns=status_cols
        )
        self._event_member_status.insert(loc=0, column='title', value=event_titles)

    @property
    def df(self):
        return self._events

    @property
    def report(self):
        return self._report


def set_column_widths(widths, worksheet, df):
    for name, width in widths.items():
        column = df.columns.get_loc(name)
        worksheet.set_column(column, column, width)
    return worksheet


def set_header_format(worksheet, df, row, format):
    for col_num, value in enumerate(df.columns.values, start=-1):
        worksheet.write(row, col_num + 1, value, format)
    return worksheet


def set_row_heights(worksheet, start, rows, height):
    for row in range(start, start + rows):
        worksheet.set_row(row, height)
    return worksheet


if __name__ == "__main__":
    data_path = Path(__file__).parent / 'data'
    results_path = Path(__file__).parent / 'results'
    events_csv = data_path / 'dates2-5.csv'
    members_csv = data_path / 'pdm_active_members.csv'
    members = Members(path=members_csv)
    members.df.to_csv(results_path / 'active_members.csv')
    events = Events(path=events_csv, members=members.df)

    report_df = events.report.copy()
    report_df.columns = [i.replace('_', ' ') for i in report_df.columns.tolist()]
    report_df.columns = [i.replace('number', '#') for i in report_df.columns]
    report_df = report_df.rename(columns={
        '# playing dancing': '# playing & dancing',
        'playing dancing': 'playing & dancing'
    })
    start_row = 2
    column_widths = {
        'date': 11,
        'title': 30,
        'deadline': 11,
        'status': 6,
        '# playing': 11,
        '# dancing': 11,
        '# playing & dancing': 11,
        '# undecided': 11,
        'playing': 40,
        'dancing': 40,
        'playing & dancing': 40,
        'undecided': 40,
        'declined': 40
    }
    report_filename = 'events_summary_' + datetime.datetime.now().strftime('%-d%m%Y_%H%M') + '.xlsx'
    writer = pd.ExcelWriter(results_path / report_filename, engine='xlsxwriter')
    report_df.to_excel(writer, sheet_name='events', index=False, startrow=start_row, header=False)
    workbook = writer.book
    worksheet = writer.sheets['events']
    header_format = workbook.add_format({
            'text_wrap': True,
            'valign': 'top',
            'fg_color': '#b0cce8',
            'border': 1
    })
    table_format = workbook.add_format({
        'text_wrap': True,
        'valign': 'top',
    })
    title_format = workbook.add_format({
        'bold': True,
        'font_size': 15
    })
    worksheet.write(0, 0, 'Events summary', title_format)
    worksheet.set_row(start_row, 30)
    worksheet.write(0, 2, datetime.datetime.now().strftime('Last updated at %I:%M%p on %B %d %Y'))
    worksheet = set_header_format(worksheet, report_df, start_row, header_format)
    worksheet = set_column_widths(column_widths, worksheet, report_df)
    worksheet = set_row_heights(worksheet, 3, len(report_df.index), 45)
    report_list = report_df.values.tolist()
    for row in range(len(report_list)):
        for col in range(len(report_list[row])):
            worksheet.write(row + start_row + 1, col, report_list[row][col], table_format)
    worksheet.freeze_panes(3, 2)
    meta_data = {
        'date': 'Date of the event',
        'title': 'Event title',
        'deadline': 'Date we have set for members to say Yes or No',
        'status': 'Y: We have informed the organisers that we are commited. N: undecided',
        '# playing': 'The number of musicians who have said Yes',
        '# dancing': 'The number of dancers who are not musicians who have said Yes',
        '# playing & dancing': 'The number of musicians who are also dancers that have said Yes',
        '# undecided': 'The number of musicians and dancers who are undecided',
        '# declined': 'The number of musicians and dancers who said No',
        'dancing': 'The names of dancers who are not musicians who have said Yes',
        'playing': 'The names of musicians and have who have said Yes',
        'playing & dancing': 'The names of musicians who are also dancers that have said Yes',
        'undecided': 'The names of musicians and dancers who are undecided',
        'declined': 'The names of musicians and dancers who said No'
    }
    meta_worksheet = workbook.add_worksheet('meta')
    meta_worksheet.write(0, 0, 'Description of columns', title_format)
    meta_worksheet.write(2, 0, 'Column name', header_format)
    meta_worksheet.write(2, 1, 'Description', header_format)
    meta_worksheet.set_row(2, 18)
    meta_worksheet.set_column(0, 0, 21)
    meta_worksheet.set_column(1, 1, 65)
    for row, (k,v) in enumerate(meta_data.items()):
        meta_worksheet.set_row(row + 3, 18)
        meta_worksheet.write(row + 3, 0, k)
        meta_worksheet.write(row + 3, 1, v)


    writer.close()
