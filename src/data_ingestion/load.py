"""
Contains the source data load functions.

"""

import logging
import pandas as pd
import parameters as param
from src.utils import helpers


def import_from_csv(file_path, expected_cols=None, drop_cols=None,
                    data_types=None, date_columns=None):
    """
    This function imports data from an external csv file into a pandas dataframe.

    It also allows optional:
        - Validation of expected columns
        - Dropping of unwanted columns
        - Mapping of data types

    NOTE:
    - Use 'data_types' (a dictionary) to specify non-date column types
      e.g. {"col1": "Int64", "col2": "string"}.
    - Use 'date_columns' (a list) to specify columns that should be parsed as dates
      e.g. ["datecol1", "timestampcol1"].

    Parameters
    ----------
    file_path : path
        Filepath of the CSV file that the data will be imported from.
    expected_cols : list[str], optional
        List of column names for validation against the actual column names.
        Default is None.
    drop_cols : list[str], optional
        List of column names to drop after import.
        Default is None.
    data_types : dict, optional
        Dictionary mapping column names to pandas dtypes.
        Default is None.
    date_columns : list[str], optional
        List of columns to parse as dates.
        Default is None.

    Returns
    -------
    df : pandas.DataFrame
    """
    logging.info(f"Importing data from {file_path}")

    # Get arguments to be used by function, based on parameters
    # General arguments
    read_csv_args = {
        "filepath_or_buffer": file_path,
        "low_memory": False}

    # Add data types or date column arguments if provided
    if data_types is not None:
        read_csv_args["dtype"] = data_types
    if date_columns is not None:
        read_csv_args["parse_dates"] = date_columns

    # Rename columns to names used in code
    rename_cols = param.INPUT_COLS_RENAME

    # Read the CSV using the provided arguments
    df = pd.read_csv(**read_csv_args).rename(columns=rename_cols)

    # If an expected columns list has been provided, then check against actual
    if expected_cols is not None:
        helpers.expected_column_check(df, file_path,
                                      expected_cols)

    # If drop columns list has been provided, drop columns listed
    if drop_cols is not None:
        df.drop(drop_cols, axis=1, inplace=True)

    return df
