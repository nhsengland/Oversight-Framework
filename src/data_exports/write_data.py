"""
Contains the functions used to write all outputs.

"""

import logging


def write_csv(df, output_path, output_name, period, include_index=True):
    """
    Writes a dataframe to a csv file.

    Parameters
    ----------
    df : pandas.DataFrame
    output_path : Path
        Folder path where output will be written.
    output_name : str
        Name to be assigned to output file name.
    period : str
        Represents the reporting period covered by the part of the
        process being run. Used in the filename.
    include_index : bool
        Determines if the index will be written to the csv.
        Default is set to True.

    Returns
    -------
    .csv file

    """
    # Set full file path / name
    file_name = output_name + period + ".csv"
    save_path = output_path / file_name

    logging.info(f"Writing data to {file_name}")

    # Save dataframe to csv
    df.to_csv(save_path, index=include_index)
