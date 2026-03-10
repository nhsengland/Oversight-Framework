import datetime
import math
import numpy as np
import os
import pandas as pd
import shutil
import warnings
import xlwings as xw
import xlsxwriter
from typing import Union

from decimal import Decimal, ROUND_HALF_UP, getcontext
from itertools import chain, combinations
from pathlib import Path

import parameters as param


# --- Project / folder manipulation functions ---

def get_project_root() -> Path:
    """
    Gets the root directory of the project.

    Returns the root path of the project relative to the file
    where it is executed.

    Returns
    -------
    Path
        A `pathlib.Path` object representing the root directory of the project.

    """
    return Path(__file__).parent.parent.parent


def remove_folder(directory):
    """
    Removes the specified folder and all its contents.

    Permanently deletes the specified directory and all of its contents,
    including subdirectories and files. If the directory does not exist,
    the function does nothing.

    Parameters
    ----------
    directory : str or Path
        The path to the folder to be removed. Can be a string or a `pathlib.Path` object.

    Returns
    -------
    None

    """
    if os.path.exists(directory):
        shutil.rmtree(directory)
    else:
        pass


def create_folder(directory):
    """
    Creates an empty folder if it does not already exist.

    Checks whether the specified directory exists and creates
    it if it does not. If an error occurs during the creation process,
    an error message is printed.

    Parameters
    ----------
    directory : str or Path
        The path to the folder to be created. Can be a string or a `pathlib.Path` object.

    Returns
    -------
    None

    """
    try:
        if not os.path.exists(directory):
            os.makedirs(directory)
    except OSError:
        print('Error: Creating directory. ' + directory)


def clear_folder(directory):
    """
    Clears all files from an existing folder.

    Removes all files from the specified directory.
    Subdirectories and their contents are not affected.

    Parameters
    ----------
    directory : str or Path
        The path to the folder to be cleared. Can be a string or a `pathlib.Path` object.

    Returns
    -------
    None

    """
    for file in os.listdir(directory):
        os.remove(os.path.join(directory, file))


def remove_file(filepath):
    """
    Removes the specified file if it exists.

    Deletes the specified file. If the file does not exist,
    the function does nothing.

    Parameters
    ----------
    filepath : str or Path
        The path to the file to be removed. Can be a string or a `pathlib.Path` object.

    Returns
    -------
    None

    """
    if os.path.exists(filepath):
        os.remove(filepath)
    else:
        pass


def check_file_exists(file_path):
    """
    Checks if a file exists and aborts the process if not.

    Parameters
    ----------
    file_path : Path
        Full file path.

    Raises
    -------
    ValueError
        If the file at the specified path does not exist, a `ValueError` is raised
        and the process is aborted.
    """
    # Validate the output path
    exists = file_path.is_file()
    if not exists:
        raise ValueError(f"""The specified output file {file_path}
                         does not exist and so the process was aborted""")


# --- Add columns/rows/groups to DataFrame functions ---

def add_group_to_df(df, group_on, group_value, count_column):
    """
    Groups a dataframe on a single column and appends it back to the original
    dataframe with a user defined value.

    Parameters
    ----------
    df : pandas.DataFrame
    group_on : str
        Name of the dataframe variable that contains the data to be grouped.
    group_value : float
        Value that will be assigned to the grouped data. e.g. if grouping
        "males" and "females" then this might be "All". Data type should be
        the same as the that in the group_on column.
    count_column : str
        Name of the dataframe variable containing the data counts.

    Returns
    -------
    pandas.Dataframe
        With grouped data appended.

    """
    # Identify the position of the group on column in the dataframe. Used for
    # inserting a new group_on column into the grouped dataframe later
    insert_position = df.columns.get_loc(group_on)

    # Create a list of dataframe columns and exclude the group on and count
    # columns
    all_fields = df.columns.values.tolist()
    fields_to_remove = [group_on, count_column]
    grouped_fields = list(set(all_fields) - set(fields_to_remove))

    # Create a new dataframe grouped on the required column
    df_grouped = df.groupby(grouped_fields,
                            as_index=False)[count_column].sum()
    # Insert a new column to represent the grouped data and apply the user
    # defined value
    df_grouped.insert(insert_position, group_on, group_value)

    # Append the grouped data to the original dataframe
    return pd.concat([df, df_grouped], ignore_index=True)


def add_subgroup_columns(df, subgroup):
    """
    Combines groups of specified columns into a single summed column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data with a breakdown.
    subgroup : dict(str, list)
        Contains new column name that will be assigned to the grouping,
        and the columns that will form the group.

    Returns
    -------
    df : pandas.DataFrame
        With subgroup column(s) added.

    """
    for subgroup_name, subgroup_cols in subgroup.items():
        df[subgroup_name] = df[subgroup_cols].sum(axis=1)

    return df


def group_numeric_values(df, source_field, group_name,
                         group_info, default_value):
    """
    Creates a new column in the dataframe based on an existing one by grouping
    numeric values in the existing column.

    Parameters
    ----------
    df : pandas.DataFrame
    source_field : str
        Name of the dataframe variable that contains the value on which the
        grouped values are based.
    group_name : str
        Name of the column that will hold the grouped information (if it
        doesn't already exist then it will be created.
    group_info : dict
        Dictionary containing the labels and ranges for each group.
    default_value : str
        String of the default value upon column creation. Can be set to
        None if not required. This can also be used to edit an existing
        column (as per group_name) if it is already present.

    Returns
    -------
    df : pandas.Dataframe
        With new column added or modified.
    """
    if default_value is not None:
        df[group_name] = default_value

    for range_label, range_info in group_info.items():
        for range_start, range_end in range_info.items():
            df.loc[df[source_field].between(range_start, range_end),
                   group_name] = range_label

    return df


def lookup_column(df, from_column, lookup, new_column):
    """
    Add a new dataframe column by looking up values in a dictionary.

    Parameters
    ----------
    df : pandas.DataFrame
    from_column : str
        Name of the column containing the original values.
    lookup : dict
        Contains the lookup from and to values.
    new_column : str
        Name of the new column containing the values to added.

    Returns
    -------
    df : pandas.DataFrame
        With added column.
    """
    # create the lookup dataframe from the lookup input
    df_lookup = pd.DataFrame(list(lookup.items()))
    df_lookup.columns = [from_column, new_column]

    # add the new column based on the lookup df
    df = df.merge(df_lookup, how="left",
                  on=[from_column])

    return df


def add_group_totals(df, columns,
                     total_value="Grand_total"):
    """
    Adds group totals to a dataframe for all specified dataframe column
    combinations e.g. if age and gender are included then function will add an all
    ages group for all individual genders, and an all genders group for all
    individual ages.
    All dataframe columns not included in the columns parameter will be summed.

    Parameters
    ----------
    df : pandas.DataFrame
    columns: list[str]
        Columns to add group totals to.
    total_value : float
        Default value to be assigned where groups are added.

    Returns
    -------
    pandas.DataFrame

    """
    # List to store the different sub-groups
    total_dfs = []

    # Combinations of columns to be replaced with total_name
    # Firstly don't replace any, then replace a single column, then 2 columns, etc
    # E.g. [[], ["sex"], ["age"], ["sex", "age"], ...]
    n_replacements = len(columns) + 1
    replace_combinations = [combinations(columns, n) for n in range(n_replacements)]
    replace_combinations = chain.from_iterable(replace_combinations)

    for columns_to_replace in replace_combinations:
        # Make a copy of df with default values for non-grouped columns
        # inserted (e.g. replace values in 'sex' with total_name)
        default_df = df.copy()

        for col in columns_to_replace:
            default_df[col] = total_value

        # Aggregate the column values / counts
        default_df = default_df.groupby(columns).sum().reset_index()

        # Add each of the subgroup dataframes just created to the total dataframe
        # list
        total_dfs.append(default_df)

    # Add each dataframe from the list of dataframes together
    return pd.concat(total_dfs, axis=0).reset_index(drop=True)


def add_missing_categories(df, category_info):
    """
    Checks a column against a list of categorical values to ensure that they
    all exist in the dataframe, and adds a dummy row with a zero count if not.
    Required for when there is no data for a specific category that still
    needs including in the output.

    Parameters
    ----------
    df : pandas.DataFrame
    category_info : dict
        Dictionary containing the column name and list of categories.

    Returns
    -------
    df : pandas.DataFrame
        Including rows with missing categories inserted with a count of 0.

    """
    category_count_0 = []

    # For each entry in the category_info, append a dictionary for that item with a count
    # of 0, for the current year
    for category_variable, category_values in category_info.items():
        for i in category_values:
            if i not in df[category_variable].values:
                category_count_0.append({category_variable: i,
                                         "Count": 0,
                                         })

        # Change category_count_0 series into a dataframe to be concatenated
        category_count_0 = pd.DataFrame(category_count_0)

        # Concatenate the category dataframe to the main dataframe
        # Any other columns are populated with 'missing'
        df = pd.concat([df, category_count_0])
        df = df.fillna("missing")

    return df


def add_subgroup_rows(df, breakdown, subgroup):
    """
    Combines groups of values in specified dataframe column into a subgroup
    and adds new rows to the dataframe with the grouped value.

    Parameters
    ----------
    df : pandas.DataFrame
        Data with breakdowns and counts.
    breakdown : list[str]
        The column(s) present in the dataframe on which the data is aggregated
        i.e. the non count/measure columns.
        This can include the column to which the subgroup function is being
        applied.
    subgroup : dict(dict(str, list))
        Contain the target column name, and for each target column another
        nested dictionary with new subgroup code that will be assigned to the new
        grouping(s), and the original subgroup values that will form the group
        e.g. {"AgeBand": {'53<71': ['53-54', '55-59', '60-64', '65-69', '70']}}.

    Returns
    -------
    df : pandas.DataFrame
        With subgroup added to target column.

    """
    # Extract the target column, and the subgroup info (a 2nd dictionary nested
    # within the subgroup dictionary)
    for subgroup_column, subgroup_info in subgroup.items():
        # For each set of items in subgroup info
        for subgroup_code, subgroup_values in subgroup_info.items():
            # Then add new rows for the subgroup
            df_subgroup = df[df[subgroup_column].isin(subgroup_values)].copy(deep=True)
            df_subgroup[subgroup_column] = subgroup_code
            df_subgroup = (
                df_subgroup.groupby([*breakdown])
                .sum()
                .reset_index()
            )
            df = pd.concat([df, df_subgroup], ignore_index=True)

    return df


# --- Convert functions ---

def convert_number_units(df, new_column_name, col_to_convert, new_units):
    """
    Converts numbers in a specified column to new units and adds it
    to dataframe
    e.g. 1,236,547 to thousands (1000) = 1,236.547.

    Parameters
    ----------
    df : pandas.DataFrame
    new_column_name : str
        Name of the new calculated column.
    col_to_convert : str
        Name of dataframe column with values to convert.
    new_units : int
        New units to convert column value to e.g. 1000 if converting to thousands,
        100000 to hundred thousands, etc.

    Returns
    -------
    df : pandas.DataFrame
    """
    if col_to_convert not in df:
        raise ValueError(f"""The column {col_to_convert} is needed to create
                         {new_column_name} but is not in the dataframe""")

    df[new_column_name] = df[col_to_convert]/new_units

    return df


# --- Excel cell functions ---

def excel_col_letter_to_col_num(col):
    """
    Converts an Excel column letter into the Excel column number e.g. if the
    column letter is D, then the output will be 4.

    Parameters
    ----------
    col : str
        Excel column letter.

    Returns
    -------
    column_number : int
        Excel column number.
    """
    column_number = ord(col[0])-ord("A") + 1
    if len(col) == 1:
        column_number
    if len(col) == 2:
        column_number = (int(math.pow(26, len(col)-1) * column_number
                             + excel_col_letter_to_col_num(col[1:])))

    return column_number


def excel_cell_to_col_num(cell):
    """
    Convert Excel cell reference to Excel numeric column position for use in
    xlwings (e.g. A1 = 1, C23 = 2).

    Parameters
    ----------
    cell : str
        Excel cell reference (e.g. "A1").

    Returns
    -------
    col_num : int
        Number indicating the equivalent Excel column number.
    """
    # Convert the cell reference to column letter(s)
    col = ''.join(filter(str.isalpha, cell))

    # Return the excel column number
    col_num = 0
    for c in col:
        col_num = col_num * 26 + (ord(c.upper()) - ord("A")) + 1

    return col_num


def excel_cell_to_row_num(cell):
    """
    Convert Excel cell reference to Excel row number for use in
    xlwings (e.g. A1 = 1, C23 = 23).

    Parameters
    ----------
    cell : str
        Excel cell reference (e.g. "A1").

    Returns
    -------
    row_num : int
        Number indicating the equivalent Excel row number.
    """
    # Convert the cell reference to row number
    row_num = int(''.join(filter(str.isdigit, cell)))

    return row_num


def excel_row_to_df_row(row, write_cell):
    """
    Converts an Excel row number into a dataframe row index position based on
    a starting cell (write_cell) in Excel e.g. if the row number is 8,
    and the write_cell is B7, then the output will be 1.

    Used for inserting empty rows into dataframes during the write process,
    where empty rows exist in Excel.

    Parameters
    ----------
    row : int
        Excel row number where empty row is required.
    write_cell : str
        Excel cell that identifies start of where df will be written.

    Returns
    -------
    index_position : int
        Number indicating the dataframe index position where the empty row needs
        inserting.
    """
    # Convert the cell reference to Excel row number
    cell_row = excel_cell_to_row_num(write_cell)

    # Calculate the index position for the empty row relative to the start cell
    index_position = row - cell_row

    return index_position


def excel_col_to_df_col(col, write_cell):
    """
    Converts an Excel column letter into a dataframe column position based on
    an a starting cell (write_cell) in Excel e.g. if the column letter is
    D, and the write_cell is B10, then the output will be 2 (3rd column in df).

    Parameters
    ----------
    col : str
        Excel column letter.
    write_cell : str
        Cell that identifies start of where df will be written.

    Returns
    -------
    column_position : int
        Number indicating which position to insert new column into dataframe.
    """
    if len(col) == 1:
        column_position = (ord(col[0])) - (ord(write_cell[0]))
    if len(col) == 2:
        column_position = (int(math.pow(26, len(col)-1)*(ord(col[0])
                                                         - ord("A") + 1)
                               + excel_col_to_df_col(col[1:], write_cell)))

    return column_position


def move_excel_cell(cell, row_change=0, col_change=0):
    """
    Takes an Excel cell reference and returns a new one any number of rows and/or
    columns up/down or along/back.

    Parameters
    ----------
    cell : str
        Excel cell reference (e.g. "A1").
    row_change : int
        Number of rows to move the cell reference (can be negative).
        Default is zero.
    col_change : int
        Number of columns to move the cell reference (can be negative).
        Default is zero.

    Returns
    -------
    cell : str
        Excel cell reference moved by the number of rows/columns required.
    """
    # Extract the row and column numbers from the write cell
    row_num = excel_cell_to_row_num(cell)
    col_num = excel_cell_to_col_num(cell)  # note that for A, col_num = 1

    # Update the row and column numbers by the required amount (should not result in
    # values less than 1)
    row_num = row_num + row_change
    col_num = col_num + col_change

    # Check that the resulting row and column number are not less than 1
    if row_num < 1:
        raise ValueError("""The move_excel_cell function has returned an invalid row
                         number (less than 1). Review the input values""")
    if col_num < 1:
        raise ValueError("""The move_excel_cell function has returned an invalid column
                         number (less than 1). Review the input values""")

    # Convert the column number to a column letter (e.g. note that this function will
    # return 0 as column A and so 1 is subtracted from the column number returned
    # earlier)
    col_letter = xlsxwriter.utility.xl_col_to_name(col_num-1)
    # Recreate the write cell based on the write_col and write_row values
    cell = col_letter + str(row_num)

    return cell


# --- Suppression / rounding functions

def round_column_to_base(column_to_round, base):
    """
    Rounds data in a series.

    Parameters
    ----------
    column_to_round : pd.Series
        A numeric series to be rounded.
    base : int
        Round to the nearest base.
        e.g. if set to 100 then all values will be rounded to the nearest 100.

    Returns
    -------
    rounded : pd.Series
        Numeric series with values rounded to the nearest set base.

    """
    # Create a new series with the rounding applied
    rounded = base * round_half_up(column_to_round/base)

    return rounded


def suppress_column(column_to_suppress,
                    lower=1, upper=7, base=5):
    """
    Follows HES disclosure control guidance.
    https://digital.nhs.uk/data-and-information/data-tools-and-services/data-services/hospital-episode-statistics/change-to-disclosure-control-methodology-for-hes-and-ecds-from-september-2018
    For sub-national counts, suppress the values of a count column
    based on upper and lower bounds, and round the values above the upper bound
    to the nearest base.

    If not national level, then apply suppression and rounding as per below logic.
    If more than or equal to lower bound and less than or equal to upper bound,
    then replace the values with "*".
    If more than upper value, then round to the nearest 5.

    The suppressed column will be returned as object data type, to prevent
    errors/warnings about data types mismatching when suppressing
    e.g. replacing float values with a string "*" in a float type column.

    Parameters
    ----------
    col_to_suppress : pd.Series
        A numeric series that should be suppressed.
    lower : int
        Lower bound - default is 1.
        Used to filter for values more than or equal to 1 (>=1).
    upper : int
        Upper bound - default is 7.
        Used to filter for values less than or equal to 7 (<=7).
    base : int
        Round to the nearest base - default is 5
        e.g. a value of 21 or 22 would round to 20,
        while value of 23 or 24 would round to 25.

    Returns
    -------
    pd.Series

    """
    # Copy of the column to suppress
    # (converted to object to prevent data types warning when suppressing)
    suppression = column_to_suppress.copy(deep=True).astype(object)

    # Filter data between lower and upper bound that should be suppressed
    # for sub-national level
    should_suppress = (column_to_suppress.between(lower, upper, inclusive="both"))
    # Filter data above upper limit to be rounded for sub-national level
    should_round = (column_to_suppress > upper)

    # Suppression and rounding logic for relevant data defined by above filters
    # If data should be suppressed, replace with *
    suppression.loc[should_suppress] = "*"

    # If data should be rounded, round to the nearest base
    suppression.loc[should_round] = (
        suppression[should_round]
        .apply(
            lambda p: base * round_half_up(p/base)
        )
    )

    return suppression


def round_half_up(argument, decimals=0):
    """
    Round a number or column to a given number of decimal places, rounding up
    on >=5, and down on <5. Eg. (1.5, 0) = 2, (2.4, 0) = 2.

    Will round negative numbers away from 0. E.g. (-0.5, 0) = -1, (-1.234, 2) == -1.23.

    A guide to using the Decimal module can be found here:
    https://docs.python.org/3/library/decimal.html

    Option to apply to a series has been included in order for ease of applying
    to user defined columns.

    Parameters
    ----------
    argument : float or pd.Series
        Number or column to be rounded.
    decimals : integer, optional
        Number of decimal places to round to. The default is 0.

    Returns
    -------
    float or pd.Series
    """

    # Set the context for rounding, the precision, and the method of rounding
    context = getcontext().copy()
    context.prec = decimals + 10
    context.rounding = ROUND_HALF_UP

    # Recursively applies the function to the column elements
    if isinstance(argument, pd.Series):
        rounded = argument.apply(
            lambda x: np.inf
            if x == np.inf
            else round_half_up(x, decimals)
        )

        return rounded

    # Creates a Decimal object from the given number, with the given
    # number of decimal places. The quantize method rounds to the nearest
    # integer, using the 'ROUND_HALF_UP' method
    n_rounded = float(
        context.create_decimal(str(argument)).quantize(
            Decimal("0." + "0" * decimals), context=context
        )
    )

    return n_rounded


# --- Dates / time period functions ---

def convert_base_fyear(year, n_years):
    """
    Amends a financial year string in the format YYYY-YY by any number of years.
    To reduce the financial years string, n_years needs to be a negative number
    To increase the financial years string, n_years needs to be a positive number.

    Parameters
    ----------

    year : str
        Base financial year.
    n_years : int
        Number of years to reduce the base value by.

    Returns
    -------
    year_reduced : str
        Reduced year value.

    """
    # Extract the start and end years from the base financial year as integers
    year_start = int(year[0:4])
    year_end = int(year[0:2] + year[5:7])

    # Create the reduced year value as a string
    year_reduced = str(year_start + n_years) + "-" + str(year_end + n_years)[2:4]

    return year_reduced


def create_year_list(df, year_field):
    """
    Creates a list of years contained in a dataframe. This list can be used
    within loops in functions used to create time series tables.

    Parameters
    ----------
    df : pandas.DataFrame
    year_field : list[str]
        Variable name that holds year data.

    Returns
    -------
    years : list
        Returns a list of years, order by oldest first.

    """
    # Creates a list of years in the dataframe to loop through, oldest year first
    years = set(df[year_field].values)
    years = list(years)
    years.sort()

    return years


def fyear_to_year_start_end(fyear):
    """
    From a standard financial year (YYYY-YY) creates year start and year end
    outputs in date format (yyyy-mm-dd).

    Parameters
    ----------
    fyear : str
        Financial year in format YYYY-YY.

    Returns
    -------
    tuple
        Containing fy_start and fy_end.
    """
    # Create fy start and end dates from the financial year input
    fy_start = datetime.date(int(fyear[:4]), 4, 1)
    fy_end = datetime.date(int(fyear[:4]) + 1, 3, 31)

    return (fy_start, fy_end)


def fyearstart_to_fyear(year_start):
    """
    From a financial year start date (ddmmmyyyy) creates financial year (yyyy-yy).

    Parameters
    ----------
    year_start : str
        Financial year start date in format ddmmmyyyy (e.g. '01APR2021').

    Returns
    -------
    fyear : str
        Financial year in format yyyy-yy (e.g. '2021-22').
    """
    # Create start year and end year from the financial year start input
    start_year = year_start[5:9]
    end_year = str(int(start_year) + 1)[2:4]

    # Combine to create the financial year
    fyear = start_year + "-" + end_year

    return fyear


def get_year_range(end_year: str, year_span: int):
    """
    Create a list of year strings, given an end year and a number of years to go back.

    NOTE: This function assumes the year format of the source data is consistent.
    It may need to be updated to match different formats.

    Parameters
    ----------
    end_year : str
        End year of range in format 01APRyyyy (e.g. '01APR2021').
    year_span : int
        Number of years in range, including the end year.

    Returns
    -------
    list[str]
        List of years, starting from the earliest year and ending with
        the provided `end_year`.

    Examples
    --------
    >>> get_year_range('01APR2021', 2)
    ['01APR2020', '01APR2021']

    """
    # Create empty list to populate with years in range
    year_range = []

    # Create range of year numbers based on year_span e.g. 3 = 0, 1, 2
    # Loop through each year number
    for n_year in range(year_span):
        # Create year based on year number and end_year
        year = (str(int(end_year[-4:])-(n_year)))
        # Add "01APR" to start of string and append to list
        year = "01APR" + year
        year_range.append(year)

    # List oldest year first
    return year_range[::-1]


def get_year_range_calendar(end_year: str, year_span: int):
    """
    Create list of calendar year strings, given an end year and a number
    of years to go back.

    Parameters
    ----------
    end_year : str
        End of the year range in the format 'yyyy'.
    year_span : int
        Number of years in the range, including the end year.

    Returns
    -------
    list[str]
        List of year strings, starting from the earliest year and ending with the
        provided `end_year`.

    Examples
    --------
    >>> get_year_range_calendar('2021', 2)
    ['2020', '2021']

    """
    # Create empty list to populate with years in range
    year_range = []

    # Create range of year numbers based on year_span e.g. 3 = 0, 1, 2
    # Loop through each year number
    for n_year in range(year_span):
        # Create year based on year number and end_year and append to list
        year = str(int(end_year)-(n_year))
        year_range.append(year)
        n_year += 1

    # List oldest year first
    return year_range[::-1]


def get_year_range_fy(end_year: str, year_span: int):
    """
    Create a list of financial year strings, given an end year and a number
    of years to go back.

    The list will include the `end_year` value and generate the financial year
    range based on the `year_span`.

    NOTE: This function can only correctly create ranges containing years from
    2000-01 onwards.

    Parameters
    ----------
    end_year : str
        End of the financial year range in the format 'yyyy-yy' (e.g., '2020-21').
    year_span : int
        Number of years in the range, including the `end_year`.

    Returns
    -------
    list[str]
        List of financial year strings, starting from the earliest year and ending
        with the provided `end_year`.

    Examples
    --------
    >>> get_year_range_fy("2020-21", 2)
    ['2020-21', '2019-20']

    """
    # Create empty list to populate with years in range
    year_range = []

    # Create range of year numbers based on year_span e.g. 3 = 0, 1, 2
    # Loop through each year number
    for n_year in range(year_span):
        # Create financial year start and end values based on the
        # year number and the end_year
        year_start = str(int(end_year[0:4])-(n_year))
        year_end = str(int(end_year[5:7])-(n_year))

        # If year_end is less than 2 digits, add a 0 at the start
        if len(year_end) < 2:
            year_end = year_end.zfill(2)

        # Create new year and append to list
        year = year_start + "-" + year_end
        year_range.append(year)

    # Return list of years, ordered so oldest year first
    return year_range[::-1]


def hes_year_to_fyear(df, year_field="Financial_year"):
    """
    Reformats the year style stored in the HES dataframe (YYYY) to standard
    financial year format (YYYY-YY). e.g. 2021 to 2020-21.

    Parameters
    ----------
    df : pandas.DataFrame
    year_field : str
        Name of the dataframe variable that contains the year value.

    Returns
    -------
    df : pandas.DataFrame
        Containing field with reformatted year.
    """
    # Refromat HES year into the required style
    df[year_field] = ("20"
                      + df[year_field].str[:2]
                      + "-"
                      + df[year_field].str[-2:])

    return df


# --- External output functions ---

def excel_file_to_new_folder(source_file, output_folder):
    """
    Saves an Excel file to a new folder with the same filename.

    Parameters
    ----------
    source_file : path
        file path of the file to be saved.
    output_folder : path
        folder path where the file is to be saved.

    Returns
    -------
    None
    """
    # Set the workbook as the file to be saved
    wb = xw.Book(source_file)
    # Extract the filename from the full filepath
    filename = wb.name
    # Set the new save path using the provided output folder
    save_path = output_folder / filename
    # Save to the new location
    wb.save(save_path)


# --- Reformat functions ---

def order_by_list(df, column, order):
    """
    Orders the dataframe based on a custom list applied to a specified column.

    Parameters
    ----------
    df : pandas.DataFrame
        Data with a breakdown.
    columm : str
        Column name to be ordered on.
    order : list[str]
        List that contains the custom order for the specified column.

    Returns
    -------
    ordered_df : pandas.DataFrame
        With subgroup column(s) added.

    """
    # Create a dummy df with the required list and the column name to sort on
    dummy = pd.Series(order, name=column).to_frame()

    # Use left merge on the dummy to return a sorted df
    ordered_df = pd.merge(dummy, df, on=column, how="left")

    return ordered_df


# --- Replace functions ---

def replace_col_value(df, col_names, replace_value):
    """
    Will replace all values in a column(s) with a specified default value
    (is currently used for Table 14 to replace invalid regional invasive
    and non-invasive non-operative diagnosis rates).

    Parameters
    ----------
    df : pandas.DataFrame
    col_names : list[str]
        Names of columns where rate values to be replaced.
    replace_value : str
        Value to replace existing rate values (e.g ":").

    Returns
    -------
    df : pandas.DataFrame
        With updated values for specified columns.
    """

    for col in col_names:
        df[col] = replace_value

    return df


def replace_nulls_multi_index(df, columns,
                              replace_value=param.NOT_APPLICABLE):
    """
    Replaces null values in a dataframe that has multi-index columns. This will
    identify the column name at any level of the mutli-index and update the
    values in any matching columns.

    The returned dataframe will have had all columns mentioned in 'columns' converted
    to object type, to avoid any data type errors
    e.g. when replacing a null value with a string in a float column.

    Note that this function could also be adapted to replace any values.

    Parameters
    ----------
    df : pandas.DataFrame
    colums : str[list]
        List of column names in which to replace the values.
    replace_value :
        Value that will replace nulls.

    Returns
    -------
    pandas.DataFrame
        Containing updated columns mentioned in 'columns' with nulls replaced with the
        replace_value specified. Note - these columns will also now be object type.
    """
    # Update all the columns to be updated to object type
    # This will stop any errors/warnings later about mismatching data types
    # e.g. trying to replace a null with a string value in a float column
    for col in df.columns:
        # Check if any target value is in the column tuple
        # and update to object type
        if any(c in col for c in columns):
            df[col] = df[col].astype(object)

    # Identify the number of levels in the dataframe
    levels = df.columns.nlevels

    idx = pd.IndexSlice

    # Use context manager to ensure Pandas won't try to infer or downcast the object
    # column silently to the data type of the replacement value when using fillna
    # This will become the default option from Pandas 3.0 so used here for future
    # proofing
    with pd.option_context("future.no_silent_downcasting", True):
        for column in columns:
            # For each column in the input list check that it exists in the dataframe
            for level in range(0, levels):
                if column in df.columns.get_level_values(level):
                    # If so then select where it exists and perform the replacement
                    select_cols = df.loc[:, idx[:, column]]
                    df.loc[:, idx[:, column]] = (select_cols.fillna
                                                 (replace_value))

    return df


# --- Remove functions ---

def remove_rows(df, remove_values):
    """
    Will remove rows from dataframe that contain the specified values.

    Parameters
    ----------
    df : pandas.DataFrame
    remove_values : list[str]
        list of values based on which the rows will be removed if found
        in any df columns.

    Returns
    -------
    df : pandas.DataFrame
        With rows removed.
    """
    for condition in remove_values:
        df = df[~df.eq(condition).any(axis=1)]

    return df


# --- Validation functions ---

def expected_column_check(df, input_name, expected_cols):
    """
    Checks whether a dataframe contains the expected columns specified, and raises an
    error and aborts the process if it doesn't.

    Parameters
    ----------
    df : pandas.DataFrame
        Containing columns to be validated.
    input_name : str
        Name of input data being checked (used in error message)
        e.g. "Alcohol source data".
    expected_cols : list[str]
        Columns expected to be found in the dataframe.

    Raises
    ------
    ValueError
        Message to alert users that expected columns were not found in dataframe.

    Returns
    -------
    None

    """
    # Get columns from dataframe to check
    cols_to_check = df.columns

    # Check dataframe contains all expected columns
    missing_cols = []
    for col in expected_cols:
        if col not in cols_to_check:
            missing_cols.append(col)

    # If any expected columns not found, raise ValueError and print missing columns
    if len(missing_cols) != 0:
        raise ValueError(
            f"Error - {input_name} does not contain expected columns {missing_cols}")


def flag_outliers_percentiles(df, col_to_check, percentile_lower,
                              percentile_upper):
    """
    Flag outlier values in a dataframe column based on the lower
    and upper percentiles specified e.g. 5th and 95th.

    This function uses the numpy percentile function to get the values
    in the existing data related to the percentiles specified,
    and then flags values in the data when they are either lower or higher
    than those existing values.
    e.g. if 5th percentile value in data = 68.123 and 95th = 92.123
    then all values < 68.123 or > 92.123 are flagged as outliers.

    Parameters
    ----------
    df : pandas.DataFrame
        Source data to check for outliers.
    col_to_check : str
        Name of column to check for outliers.
    percentile_lower : int
        Lower percentile e.g. 5.
    percentile_upper : int
        Upper percentile e.g. 95.

    Returns
    -------
    df : pandas.DataFrame
        Source data with a new column 'Outlier_Check' added flagging
        any outliers within the checked column with a 1.

    """
    # Order column values in ascending order
    df.sort_values(by=[col_to_check], ascending=True, inplace=True)

    # Get percentile values from data
    percentile_lower_value = np.percentile(df[col_to_check],
                                           percentile_lower,
                                           method="lower")

    percentile_upper_value = np.percentile(df[col_to_check],
                                           percentile_upper,
                                           method="higher")

    # Add outlier flag where values are higher/lower than percentile values
    df["Outlier_Check"] = 0
    df.loc[(df[col_to_check] > percentile_upper_value) |
           (df[col_to_check] < percentile_lower_value),
           "Outlier_Check"] = 1

    return df


def flag_values_outsidelimits(df, col_to_check, lower_limit, upper_limit,
                              include_limits=True):
    """
    Flag values in a dataframe column outside the lower and upper limits specified.
    By default it flags where value is less than or equal to lower limit or
    greater than or equal to upper limit
    e.g. values of -5, -6, 5 or 6 would be flagged if the lower limit
    was -5 and the upper limit was 5.

    To exclude limit values (e.g. switch to < and >) set include_limits to False.

    Parameters
    ----------
    df : pandas.DataFrame
        Source data to apply flags to.
    col_to_check : str
        Name of column containing values to check.
    lower_limit : int
        Lower value to flag values against e.g. -5.
    upper_limit : int
        Upper value to flag values against e.g. -5.
    include_limits : bool
        Sets whether limit values are included when check is performed.
        Default is True (limit values are included).

    Returns
    -------
    df : pandas.DataFrame
        Source data with a new column 'BreachFlag' added flagging
        any breach values with a 'Y'.

    """
    # Set default flag value for no breach
    df["BreachFlag"] = "N"

    if include_limits:
        # Update value to 'Y' where value is <= lower limit or >= upper limit
        df.loc[(df[col_to_check] <= lower_limit) |
               (df[col_to_check] >= upper_limit), "BreachFlag"] = "Y"
    elif include_limits is False:
        # Update value to 'Y' where value is < lower limit or > upper limit
        df.loc[(df[col_to_check] < lower_limit) |
               (df[col_to_check] > upper_limit), "BreachFlag"] = "Y"

    return df


def invalid_row_check(df, val_type, invalid_condition, val_groups, output_path,
                      invalid_message, output_limit=None):
    """
    Checks for any invalid rows in a DataFrame based on condition specified,
    then outputs those rows to the .csv file specified by 'output_path'
    and prints a message to the user.

    Parameters
    ----------
    df : pandas.DataFrame
        Data to be validated.
    val_type : str
        Type of validation - valid options are 'error' or 'warning'.
        In both cases the invalid rows are outputted and the invalid_message printed,
        but 'error' means the process is aborted, while 'warning' means the process
        will continue.
    invalid_condition : str
        Condition that defines what an invalid value is e.g.
        "Org_code.isnull()" if null values in Org_code column need to be flagged.
    val_groups : list[str]
        Columns to group output by - this will also filter only for unique
        values in those combined rows and sort by those columns
        e.g. rows where Org_code is null, outputted by unique combos of
        ["DH_geography_code", "Category"].
    output_path : str
        Filepath (including name) of .csv file to save invalid rows output to.
    invalid_message : str
        Message to be displayed to users when invalid rows are discovered
        - a formatted string can be used when references to other parameters
        is needed e.g 'f"Org_code values for submitting ICBs could not be found,
        invalid rows have been outputted to {output_path}"'.
    output_limit : int, optional
        Number of rows to limit the output to e.g if set to 1, only one invalid
        row will be outputted to file.

        Default is None - means all rows will be outputted.


    Raises
    ------
    warning or ValueError
        Message to warn users of invalid rows, where their details have been saved,
        and any recommended actions.

    Returns
    -------
    None.

    """
    # Check val_type specified is valid
    validate_value_with_list("val_type", val_type, ["error", "warning"])

    # Filter data for invalid rows
    df_invalid = df.query(invalid_condition)

    # If output limit specified, select only rows required
    if output_limit is not None:
        df_invalid = df_invalid.head(output_limit)

    if val_groups is not None:
        # Filter/group/sort results by validation groupings
        df_invalid = df_invalid[val_groups].drop_duplicates().sort_values(by=val_groups)

    # Delete validation output file if already exists
    remove_file(output_path)

    # If invalid rows have been found
    if not df_invalid.empty:
        # For 'error' validation types
        if val_type == "error":
            # Output invalid rows to validation checks area and raise ValueError
            # - this will abort the process
            df_invalid.to_csv(output_path, index=False)
            raise ValueError(invalid_message)

        # For 'warning' validation types
        elif val_type == "warning":
            # Output invalid rows to validation checks area and raise warning
            # - this won't abort the process
            df_invalid.to_csv(output_path, index=False)
            warnings.warn(invalid_message)


def validate_value_with_list(check_name, value, valid_values):
    """
    Checks a string against a list of strings and aborts the process if it is not
    found in the list.

    Parameters
    ----------
    check_name : str
        Name of the item being checked that will be returned in the system
        exit message.
    value : str
        Value to be checked.
    valid_values : list[str]
        Contains the valid values to check against.
    """
    if value not in valid_values:
        raise ValueError(f"""An invalid value has been entered in the {check_name} input.
                         Only {valid_values} are valid values""")


def valid_nhsnumber(nhs_number):
    """
    Check whether an NHS number is valid based on the following criteria:
    1. The NHS number must be 10 characters in length.
    2. The NHS number must only consist of numeric digits (0-9).
    3. The NHS number is not in a list of invalid numbers
    4. The check digit (the last digit) in the NHS number must be calculated correctly
    (see https://www.datadictionary.nhs.uk/attributes/nhs_number.html)

    The checks are applied sequentially, with any failure resulting in False being
    returned. If all checks pass, then True is returned to indicate the number is valid.

    Parameters
    ----------
    nhs_number : int or str
        NHS number to be checked - the function will accept integers and strings.
        Function converts all integers to strings and removes any spaces before checking.

    Returns
    -------
    valid_check : bool
        Returns True if the NHS number is valid according to the specified criteria.
        Returns False if the NHS number is not valid.

    Examples
    --------
    >>> valid_nhsnumber(1234567881)
    True

    >>> valid_nhsnumber("A87654321")
    False

    Example of how to use for a DataFrame column, with the result stored in an
    "VALID_NHS_NUMBER" column
    >>> df["VALID_NHS_NUMBER"] = df["NHS_NUMBER"].apply(valid_nhsnumber)

    Or if flagging invalid values
    >>> df["INVALID_NHS_NUMBER"] = (
        df["NHS_NUMBER"].apply(lambda x: not valid_nhsnumber(x))
            )
    """
    # Convert NHS number to string for checks and remove any spaces, in case number has
    # been stored as integer or in string 'xxx xxx xxxx' format
    nhs_number = str(nhs_number).replace(" ", "")

    # Set default to True for valid
    valid_check = True

    # Run each check, and if one fails then set valid_check to False and finish checks
    # Check 1: NHS number is 10 characters in length and Check 2: NHS number is numeric
    if len(nhs_number) != 10 or not nhs_number.isnumeric():
        valid_check = False

    # If value still valid, run Check 3: NHS number not in list of invalid numbers
    if valid_check:
        invalid_nhsnumbers = ["0000000000", "1111111111", "2222222222", "3333333333",
                              "4444444444", "5555555555", "6666666666", "7777777777",
                              "8888888888", "9999999999", "2333455667", "1000000001",
                              "2000000002", "3000000003", "4000000004", "5000000005",
                              "6000000006", "7000000007", "8000000008", "9000000009"]

        if nhs_number in invalid_nhsnumbers:
            valid_check = False

    # If value still valid, run Check 4: NHS number check digit (last digit) is valid
    if valid_check:

        # Select first nine values from NHS number and multiply by weighting factors
        num1 = int(nhs_number[0]) * 10
        num2 = int(nhs_number[1]) * 9
        num3 = int(nhs_number[2]) * 8
        num4 = int(nhs_number[3]) * 7
        num5 = int(nhs_number[4]) * 6
        num6 = int(nhs_number[5]) * 5
        num7 = int(nhs_number[6]) * 4
        num8 = int(nhs_number[7]) * 3
        num9 = int(nhs_number[8]) * 2

        # Add results together
        total_num = (num1 + num2 + num3 + num4 + num5 + num6 + num7 + num8 + num9)

        # Divide by 11 and return the remainder
        remainder = total_num % 11

        # Subtract remainder from 11 to get the calculated check digit
        # (if result is 11, set to 0)
        calc_check_digit = 11 - remainder
        if calc_check_digit == 11:
            calc_check_digit = 0

        # Get submitted check digit from last value of submitted NHS number
        sub_check_digit = int(nhs_number[9])

        # If calculated check digit is 10, or it doesn't match check digit in NHS number,
        # then NHS number is invalid and False is returned
        if (calc_check_digit == 10) | (calc_check_digit != sub_check_digit):
            valid_check = False

    # Return valid_check value
    return valid_check


# --- Dataframe info functions ---

def count_df_width(df):
    """
    Counts the number of columns in a DataFrame including the index columns.

    Parameters
    ----------
    df : pandas.DataFrame

    Returns
    -------
    count of columns including index : int

    """
    return df.columns.size + df.index.nlevels


# --- Add calculations/derived fields ---

def add_percent_or_rate(df, new_column_name, numerator,
                        denominator, multiplier=1):
    """
    Adds a percent or rate to a dataframe based on specified column inputs.

    Parameters
    ----------
    df : pandas.DataFrame
    new_column_name : str
        Name of the new calculated column.
    numerator : str
        Name of dataframe column that contains the numerator values.
    denominator : str
        Name of dataframe column that contains the denominator values.
    multiplier : int
        Value by which the calculated field will be multiplied by e.g. set to
        100 for percents. If no multiplier is needed then the parameter should
        be excluded or set to 1.

    Returns
    -------
    pandas.DataFrame
    """
    if numerator not in df:
        raise ValueError(f"""The column {numerator} is needed to create
                         {new_column_name} but is not in the dataframe""")
    if denominator not in df:
        raise ValueError(f"""The column {denominator} is needed to create
                         {new_column_name} but is not in the dataframe""")

    df[new_column_name] = ((df[numerator]/df[denominator] * multiplier))

    return df


def add_organisation_type(df, org_code_column,
                          include_level=True, missing_value="None"):
    """
    Adds a new organisation type and level columns to a dataframe
    based on the entity codes in the organisation reference data.

    Organisation level is optional.

    Parameters
    ----------
    df : pandas.DataFrame
    org_code_column : str
        Name of the column that will contains the organisation codes.
    include_level : bool
        Determines if the organisation level column will be added.
        Set to True by default.
    missing_value : str
        Value that will be returned if no organisation type can be assigned.

    Returns
    -------
    pandas.DataFrame

    """
    # Set the names of the new columns
    col_org_type = "Org_type"
    col_org_level = "Org_level"

    # Set the new columns as the default missing value
    df["Org_type"] = missing_value
    df["Org_level"] = missing_value

    # Set the Org Type
    df.loc[df[org_code_column].str.startswith(("E06", "E07", "E08", "E09", "E10")),
           [col_org_type, col_org_level]] = ["LA", "Local"]
    df.loc[df[org_code_column].str.startswith(("E12")),
           [col_org_type, col_org_level]] = ["LARegion", "Regional"]
    df.loc[df[org_code_column].str.startswith(("E38")),
           [col_org_type, col_org_level]] = ["SubICB", "Local"]
    df.loc[df[org_code_column].str.startswith(("E54")),
           [col_org_type, col_org_level]] = ["ICB", "Local"]
    df.loc[df[org_code_column].str.startswith(("E40")),
           [col_org_type, col_org_level]] = ["NHSERegion", "Regional"]
    df.loc[df[org_code_column].str.startswith(("E92")),
           [col_org_type, col_org_level]] = ["National", "National"]

    # Drop the org level column if not required
    if not include_level:
        df = df.drop(columns=[col_org_level])

    return df


def add_column_difference(df, new_column_name="Difference"):
    """
    Adds a difference column to a dataframe based on the last 2 columns.

    Parameters
    ----------
    df : pandas.DataFrame
    new_column_name : str
        Name of the new calculated column. Set by default to 'Difference'.

    Returns
    -------
    pandas.DataFrame
    """
    # Select the last 2 columns in the dataframe
    df_columns = df.iloc[:, -2:]
    from_column = df_columns.iloc[:, 0]
    to_column = df_columns.iloc[:, 1]
    # Extract the column names of the 2 columns on which the calculation will
    # be performed
    from_column_name = from_column.name
    to_column_name = to_column.name

    # Check for numeric values in the 2 columns
    if from_column.dtypes not in ["integer", "float"]:
        raise ValueError(f"""A difference calculation is being performed on column
                         ({from_column_name}) that contains non-numeric values""")
    if to_column.dtypes not in ["integer", "float"]:
        raise ValueError(f"""A difference calculation is being performed on column
                         ({to_column_name}) that contains non-numeric values""")

    # Add a new column with the calculated difference
    df[new_column_name] = (to_column - from_column)

    return df


def add_column_perc_difference(df, from_column, to_column,
                               new_column_name="perc_difference"):
    """
    Adds a percentage difference column to a dataframe based on two
    defined columns.

    Parameters
    ----------
    df : pandas.DataFrame
        Contains the two defined columns.
    from_column : str
        Name of the column representing the 'from' data in the change comparison
        e.g. if comparing 2021-22 data with 2022-23, would be 2021-22 column.
    to_column : str
        Name of the column representing the 'to' data in the change comparison
        e.g if comparing 2021-22 data with 2022-23, would be 2022-23 column.
    new_column_name : str
        Name of the new calculated column. Set by default to 'perc_difference'.

    Returns
    -------
    pandas.DataFrame
    """
    # Check for numeric values in the 2 columns
    if df[from_column].dtypes not in ["integer", "float"]:
        raise ValueError(
            f"""A difference calculation is being performed on column ({from_column})
            that contains non-numeric values""")
    if df[to_column].dtypes not in ["integer", "float"]:
        raise ValueError(
            f"""A difference calculation is being performed on column ({to_column})
            that contains non-numeric values""")

    # Add a new column with the calculated difference
    df[new_column_name] = ((df[to_column] - df[from_column])/df[from_column])*100

    # Where both to and from values are 0, set percentage difference to 0
    df.loc[(df[to_column] == 0) & (df[from_column] == 0), new_column_name] = 0

    return df


def add_average_of_columns_year(df, end_column, number_cols,
                                year_format, new_column_name="YearAverage"):
    """
    Adds an average value column to a dataframe based on a specified subset of
    year columns.

    Parameters
    ----------
    df : pandas.DataFrame
        Containing year columns to calculate average from - all columns should
        be named per the year and have the same format (see year_format below).
    end_column : str
        The name of the final year column used to define the subset of data the average
        will be calculated from (e.g "01APR2022" or "2022-23").
    number_cols : int
        The number of columns to be used to calculate the average (e.g to calculate
        a 3 year average, number_cols will equal 3).

        NOTE - this includes 0's but excludes null values
        e.g. if a value for one of the year columns is null, then the average
        will be based on the other 2 years of data, but if it is 0 then it will
        remain as a 3 year average.
    year_format : str
        Indicates the format of the year columns.
        Allowed values:
            "fyear_start" (DDMMMYYYY format e.g. 01APR2022)
            "fyear" (YYYY-YY format e.g. 2022-23)
    new_column_name : str, optional
        Name of the new calculated column.
        Default value is "YearAverage".

    Returns
    -------
    df : pandas.DataFrame
        Containing input data with an average value column added.
    """

    # Check valid year format supplied
    validate_value_with_list("add_average_of_columns_year function year_format",
                             year_format, ["fyear_start", "fyear"])

    # Create list of column names to be used when calculating average
    # based on year format specified
    if year_format == "fyear_start":
        column_list = get_year_range(end_column, number_cols)
    elif year_format == "fyear":
        column_list = get_year_range_fy(end_column, number_cols)

    # Check all columns required for average are in dataframe
    expected_column_check(df, "add_average_of_columns_year input dataframe", column_list)

    # Use column name list to create a subset of the dataframe from which the mean
    # will be calculated from
    df_columns = df[column_list]

    for column in df_columns:
        if df[column].dtypes not in ["integer", "int64", "float"]:
            raise ValueError(
                f"""add_average_of_columns_year function is being performed on column
                ({column}) that contains non-numeric values""")

    # Calculate the mean for the subset of columns
    average_columns = df_columns.mean(axis=1)
    # Append mean as a field to the original full dataframe
    df[new_column_name] = average_columns

    return df


def days_between(df, d1, d2, d1_format, d2_format):
    """
    Finds the number of days between two columns containing dates in a string
    format and saves it to a 'days_diff' column in the returned dataframe.

    Parameters
    ----------
    df : pandas.DataFrame
        Dataframe containing columns specified in d1 and d2.
    d1 : str
        Name of first column, in df, with dates to be compared against d2 e.g
        record_start_date.
    d2 : str
        Name of second column, in df, with dates to be compared against d1 e.g.
        record_end_date.
    d1_format : str
        Format of date in d1 column e.g. 1989-12-31 would be '%Y-%m-%d',
        31/12/1989 would be '%d/%m/%Y'
        See https://docs.python.org/3/library/datetime.html#strftime-and-strptime-format-codes
    d2_format : str
        Format of date in d2 column.

    Returns
    -------
    df : pandas.DataFrame
        Original dataframe with a 'days_diff' column added, populated with the
        difference between the dates in columns d1 and d2 in days.

    """
    # Convert columns to datetime format
    d1_dtime = d1 + "_dtime"
    d2_dtime = d2 + "_dtime"

    df[d1_dtime] = pd.to_datetime(df[d1], format=d1_format)
    df[d2_dtime] = pd.to_datetime(df[d2], format=d2_format)

    # Calculate difference between columns
    df["days_diff"] = (df[d2_dtime] - df[d1_dtime]).dt.days

    # Drop datetime columns not needed
    df.drop(columns=[d1_dtime, d2_dtime], inplace=True)

    return df


def low_numerator_warning(df, calculated_column, numerator_column,
                          low=25, flag="!"):
    """
    For a calculated field, checks each row of the numerator column for values
    below a defined level and flags when this condition is met, in a new column.

    Parameters
    ----------
    df : pandas.DataFrame
    calculated_column : str
        Name of the calculated field. Used for part of the naming of the new
        column.
    numerator_column : str
        Column that contains the numerator data.
    low : int
        A flag will be added if the numerator is lower than this value.
    flag : int
        The flag value that will be shown in the new column.

    Returns
    -------
    pandas.DataFrame
    """
    # Set the name of the new column based on the name of the calculated field
    new_column_name = calculated_column + "_warning"
    # For each row, where the condition is met, add the flag,
    # otherwise leave empty
    df[new_column_name] = np.where(df[numerator_column] < low, flag, "")

    return df


def add_subtotals(df, columns,
                  total_name="Grand_Total"):
    """
    Add row totals and sub-totals to a dataframe for all specified dataframe
    column combinations.

    Parameters
    ----------
    df : pandas.DataFrame
    columns : list[str]
        Columns to use in the breakdowns (e.g. age, sex, etc).
    total_name : str
        Default value to be assigned where totals are added.

    Returns
    -------
    pandas.DataFrame

    """

    # List to store the different sub-groups
    total_dfs = []

    # Combinations of columns to be replaced with total_name
    # Firstly don't replace any, then replace a single column, then 2 columns, etc
    # E.g. [[], ["sex"], ["age"], ["sex", "age"], ...]
    n_replacements = len(columns) + 1
    replace_combinations = [combinations(columns, n) for n in range(n_replacements)]
    replace_combinations = chain.from_iterable(replace_combinations)

    for columns_to_replace in replace_combinations:
        # Make a copy of df with default values for non-grouped columns
        # inserted (e.g. replace values in 'sex' with total_name)
        default_df = df.copy()

        for col in columns_to_replace:
            default_df[col] = total_name

        # Aggregate the column values / counts
        default_df = default_df.groupby(columns).sum().reset_index()

        # Add each of the subgroup dataframes just created to the total dataframe
        # list
        total_dfs.append(default_df)

    # Add each dataframe from the list of dataframes together
    return pd.concat(total_dfs, axis=0).reset_index(drop=True)


# --- Sorting/ranking functions

def first_ranked_within_group(df, group_by, order_by, ascending):
    """
    Sorts records within a group, and returns the first value only within each group.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame to extract records from.
    group_by : list[str]
        Fields to group by. This group will have unique values in the final output.
        e.g. if group_by = ["FILENAME", "PATIENTID"] then each PATIENTID will only exist
        once per FILENAME.
    order_by : list[str]
        Fields to order records within each group by. Nulls are always sorted
        to the end.
    ascending : Union[bool, list[bool]]
        Ascending option passed to pandas.DataFrame.sort_values. The number of booleans
        passed should match the number of strings in the order_by list.

    Returns
    -------
    df: pd.DataFrame
        Containing the first record for each group.
    """

    # Apply the sorting and select the first value in each group
    df = (df
          .sort_values(order_by, ascending=ascending, na_position="last")
          .groupby(group_by)  # Preserves within-group sorting
          .head(1)  # Pick top value
          .reset_index(drop=True)
          )

    return df
