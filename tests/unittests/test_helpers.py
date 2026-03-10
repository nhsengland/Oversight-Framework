"""
This module defines the unit tests for functions in helpers.py.
"""

from datetime import datetime
import numpy as np
import os
import pandas as pd
import pytest

import src.utils.helpers as helpers
import parameters as param


# --- Add/create functions ---
def test_add_average_of_columns_year_fyear():
    """
    Tests the add_average_of_columns_year function, which adds an average value
    column to a dataframe based on a specified subset of year columns.

    Tests when year columns are in the 'fyear' format e.g. 2022-23.
    """

    df_input = pd.DataFrame(
        {
            "2022-23": [5,  10, 15,   20],
            "2021-22": [10, 15, 20,   25],
            "2020-21": [15, 20, 25,   30],
            "2019-20": [20, 25, 30,   0],
            "2018-19": [25, 0,  None, None],
        }
    )

    df_expected = pd.DataFrame(
        {
            "2022-23": [5,  10, 15,   20],
            "2021-22": [10, 15, 20,   25],
            "2020-21": [15, 20, 25,   30],
            "2019-20": [20, 25, 30,   0],
            "2018-19": [25, 0,  None, None],
            "YearAverage": [15, 14, 22.5, 18.75]
        }
    )

    df_actual = helpers.add_average_of_columns_year(
        df=df_input,
        end_column="2022-23",
        number_cols=5,
        year_format="fyear")

    pd.testing.assert_frame_equal(df_actual, df_expected)


def test_add_average_of_columns_year_fyearstart():
    """
    Tests the add_average_of_columns_year function, which adds an average value
    column to a dataframe based on a specified subset of year columns.

    Tests when year columns are in the 'fyear_start' format e.g. 01APR2022.
    """

    df_input = pd.DataFrame(
        {
            "01APR2022": [5,  10, 15,   20],
            "01APR2021": [10, 15, 20,   25],
            "01APR2020": [15, 20, 25,   30],
            "01APR2019": [20, 25, 30,   0],
            "01APR2018": [25, 0,  None, None],
        }
    )

    df_expected = pd.DataFrame(
        {
            "01APR2022":   [5,  10, 15,   20],
            "01APR2021":   [10, 15, 20,   25],
            "01APR2020":   [15, 20, 25,   30],
            "01APR2019":   [20, 25, 30,   0],
            "01APR2018":   [25, 0,  None, None],
            "YearAverage": [15, 14, 22.5, 18.75]
        }
    )

    df_actual = helpers.add_average_of_columns_year(
        df=df_input,
        end_column="01APR2022",
        number_cols=5,
        year_format="fyear_start")

    pd.testing.assert_frame_equal(df_actual, df_expected)


def test_add_column_perc_difference_defaultcolname():
    """
    Tests the add_column_perc_difference function, which adds a percentage
    difference column to a dataframe based on two specified columns.
    Tests using the default column name "perc_difference".
    """

    df_input = pd.DataFrame(
        {
            "org": ["A", "B", "C", "D", "E", "F", "G"],
            "last_year": [None, None, 10.0, 0.0, 8.0, 8.0, 10.0],
            "this_year": [None, 10.0, None, 0.0, 8.0, 10.0, 8.0]
        }
    )

    df_expected = pd.DataFrame(
        {
            "org":             ["A", "B",   "C",  "D", "E", "F", "G"],
            "last_year":       [None, None, 10.0, 0.0, 8.0, 8.0, 10.0],
            "this_year":       [None, 10.0, None, 0.0, 8.0, 10.0, 8.0],
            "perc_difference": [None, None, None, 0.0, 0.0, 25.0, -20.0]
        }
    )

    df_actual = helpers.add_column_perc_difference(
        df=df_input,
        from_column="last_year",
        to_column="this_year"
    )

    pd.testing.assert_frame_equal(df_actual, df_expected)


def test_add_column_perc_difference_newcolname():
    """
    Tests the add_column_perc_difference function, which adds a percentage
    difference column to a dataframe based on two specified columns.
    Tests using a new column name "% change (this year vs last year)".
    """

    df_input = pd.DataFrame(
        {
            "org": ["A", "B", "C", "D", "E", "F", "G"],
            "last_year": [None, None, 10.0, 0.0, 8.0, 8.0, 10.0],
            "this_year": [None, 10.0, None, 0.0, 8.0, 10.0, 8.0]
        }
    )

    df_expected = pd.DataFrame(
        {
            "org":             ["A", "B",   "C",  "D", "E", "F", "G"],
            "last_year":       [None, None, 10.0, 0.0, 8.0, 8.0, 10.0],
            "this_year":       [None, 10.0, None, 0.0, 8.0, 10.0, 8.0],
            "% change (this year vs last year)": [None, None, None, 0.0, 0.0,
                                                  25.0, -20.0]
        }
    )

    df_actual = helpers.add_column_perc_difference(
        df=df_input,
        from_column="last_year",
        to_column="this_year",
        new_column_name="% change (this year vs last year)"
    )

    pd.testing.assert_frame_equal(df_actual, df_expected)


def test_add_group_to_df():
    """
    Tests the add_group_to_df function, which groups a dataframe on a single
    column and appends it back to the original dataframe.
    """

    input_df = pd.DataFrame(
        {
            "Sex": [1, 1, 1, 2, 2, 2],
            "Age": [20, 22, 19, 20, 19, 82],
            "Count": [20, 10, 10, 5, 2, 1],
        }
    ).sort_values(by=["Sex", "Age", "Count"])

    expected = pd.DataFrame(
        {
            "Sex": [1, 1, 1, 2, 2, 2, 3, 3, 3, 3],
            "Age": [20, 22, 19, 20, 19, 82, 20, 22, 19, 82],
            "Count": [20, 10, 10, 5, 2, 1, 25, 10, 12, 1],
        }
    ).sort_values(by=["Sex", "Age", "Count"])

    group_on = "Sex"
    group_value = 3
    count_column = "Count"

    actual = helpers.add_group_to_df(input_df,
                                     group_on,
                                     group_value,
                                     count_column)

    pd.testing.assert_frame_equal(actual.reset_index(drop=True),
                                  expected.reset_index(drop=True))


def test_add_missing_categories():
    """
    Tests that the add_missing_categories function works as expected, which adds all
    given categories to the dataframe with a count of 0.

    """

    input_df = pd.DataFrame(
        {
            "Age_group": ["16-24", "25-34", "35-44", "45-54", "55-64",
                          "65-74"],
            "Count": [100, 200, 400, 800, 2000, 100]
        }
    )

    expected = pd.DataFrame(
        {
            "Age_group": ["16-24", "25-34", "35-44", "45-54", "55-64", "65-74",
                          "<16", "75+"],
            "Count": [100, 200, 400, 800, 2000, 100, 0, 0]
        }
    )

    category_info = {"Age_group": ["<16", "16-24", "25-34",
                                   "35-44", "45-54", "55-64",
                                   "65-74", "75+"]}

    actual = helpers.add_missing_categories(input_df, category_info)

    pd.testing.assert_frame_equal(actual.reset_index(drop=True),
                                  expected.reset_index(drop=True))


def test_add_percent_or_rate():
    """
    Tests the add_percent_or_rate function, which adds a calculated percentage
    or rate to the dataframe based on defined inputs.
    """

    input_df = pd.DataFrame(
        {
            "Numerator_Col": [50, 100, 25, 0],
            "Denominator_Col": [100, 800, 100, 0]
        }
    )

    expected = pd.DataFrame(
        {
            "Numerator_Col": [50, 100, 25, 0],
            "Denominator_Col": [100, 800, 100, 0],
            "New_Col_Name": [50, 12.5, 25, np.nan]}
    )

    actual = helpers.add_percent_or_rate(
        input_df,
        new_column_name="New_Col_Name",
        numerator="Numerator_Col",
        denominator="Denominator_Col",
        multiplier=100)

    pd.testing.assert_frame_equal(actual, expected)


def test_add_percent_or_rate_no_multiplier():
    """
    Tests the add_percent_or_rate function, which adds a calculated percentage
    or rate to the dataframe based on defined inputs. This version tests the
    function when no multiplier is supplied.
    """

    input_df = pd.DataFrame(
        {
            "Numerator_Col": [50, 100, 25, 0],
            "Denominator_Col": [100, 800, 100, 0]
        }
    )

    expected = pd.DataFrame(
        {
            "Numerator_Col": [50, 100, 25, 0],
            "Denominator_Col": [100, 800, 100, 0],
            "New_Col_Name": [0.5, 0.125, 0.25, np.nan]}
    )

    actual = helpers.add_percent_or_rate(
        input_df,
        new_column_name="New_Col_Name",
        numerator="Numerator_Col",
        denominator="Denominator_Col")

    pd.testing.assert_frame_equal(actual, expected)


def test_add_organisation_type():
    """
    Tests the add_organisation_type function.
    """

    input_df = pd.DataFrame(
        {
            "Org_code": ["E92000001", "E06000001", "E07000001", "E08000001",
                         "E09000001", "E10000001", "E12000001", "E38000001",
                         "E40000001", "E54000001", "E99999999"],
        }
    )

    expected = pd.DataFrame(
        {
            "Org_code": ["E92000001", "E06000001", "E07000001", "E08000001",
                         "E09000001", "E10000001", "E12000001", "E38000001",
                         "E40000001", "E54000001", "E99999999"],
            "Org_type": ["National", "LA", "LA", "LA",
                         "LA", "LA", "LARegion", "SubICB",
                         "NHSERegion", "ICB", "None"],
            "Org_level": ["National", "Local", "Local", "Local",
                          "Local", "Local", "Regional", "Local",
                          "Regional", "Local", "None"],
        }
    )

    actual = helpers.add_organisation_type(
        input_df,
        org_code_column="Org_code",
        include_level=True
    )

    pd.testing.assert_frame_equal(actual, expected)


def test_add_subgroup_columns():
    """
    Tests add_subgroup_columns function, which combines groups of columns
    into a single summed column. This tests the function using Table Code.
    """
    input_df = pd.DataFrame(
        {
            "A": [0, 10, 10, 20],
            "B": [0, 20, 10, 0],
            "C1": [0, 15, 5, 10],
            "C2": [0, 5, 50, 100],
            "D": [0, 10, 10, 0],
        }
    )

    expected = pd.DataFrame(
        {
            "A": [0, 10, 10, 20],
            "B": [0, 20, 10, 0],
            "C1": [0, 15, 5, 10],
            "C2": [0, 5, 50, 100],
            "D": [0, 10, 10, 0],
            "A and C1": [0, 25, 15, 30],
            "A to C2": [0, 50, 75, 130],
        }
    )

    actual = helpers.add_subgroup_columns(
        input_df,
        subgroup={"A and C1": ["A", "C1"],
                  "A to C2": ["A", "B", "C1", "C2"]
                  }
    )

    pd.testing.assert_frame_equal(actual.reset_index(drop=True),
                                  expected.reset_index(drop=True))


def test_add_subgroup_rows():
    """
    Tests add_subgroup_rows, which adds extra subgroup rows
    based on the subgroup input. This tests the function using age groups.
    """
    input_df = pd.DataFrame(
        {
            "Parent_Code": ["ENG", "ENG", "ENG", "ENG", "ENG", "ENG"],
            "Row_Def": ["50", "51-52", "60", "65-69", "70", "71-73"],
            "Total": [10, 10, 10, 20, 30, 10]
        }
    )

    expected = pd.DataFrame(
        {
            "Parent_Code": ["ENG", "ENG", "ENG", "ENG", "ENG", "ENG", "ENG", "ENG"],
            "Row_Def": ["50", "51-52", "60", "65-69", "70", "71-73", "50-52", "65-70"],
            "Total": [10, 10, 10, 20, 30, 10, 20, 50]
        }
    )

    actual = helpers.add_subgroup_rows(
        input_df,
        breakdown=["Parent_Code", "Row_Def"],
        subgroup={"Row_Def": {"50-52": ["50", "51-52"],
                              "65-70": ["65-69", "70"]}},
    )

    pd.testing.assert_frame_equal(actual.reset_index(drop=True),
                                  expected.reset_index(drop=True))


def test_create_year_list():
    """
    Tests the create_year_list function, which creates a list of years
    contained within the year field of a dataframe and orders the list by
    oldest year first.
    """
    input_df = pd.DataFrame(
        {
            "CollectionYearRange": ["2020-21", "2018-19", "2020-21", "2017-18",
                                    "2016-17"],
            "Parent_Org_Code": ["A", "A", "D", "H", "D"],
            "Row_Def": ["50", "51-52", "60", "50", "51-52"],
            "Total": [10, 50, 50, 100, 10],
        }
    )

    expected = ["2016-17", "2017-18", "2018-19", "2020-21"]

    actual = helpers.create_year_list(
        input_df,
        year_field="CollectionYearRange",
    )

    assert actual == expected


def test_days_between_formatdiff():
    """
    Tests the days_between function, which calculates the number of days
    between two non-date type columns in a specified dataframe and populates
    a 'date_diff' column in that dataframe with the results.

    Tests dates with different formats.

    """
    input_df = pd.DataFrame(
        {
            "Org": ["A10000", "B10000", "C10000", "D10000", "E10000"],
            "Date1": ["15/01/2022", "15/01/2022", "15/01/2022", "15/01/2022",
                      "15/01/2022"],
            "Date2": ["2023-01-20", "2023-01-15", "2023-01-10", "2022-01-15",
                      None]
        }
    )

    expected = pd.DataFrame(
        {
            "Org": ["A10000", "B10000", "C10000", "D10000", "E10000"],
            "Date1": ["15/01/2022", "15/01/2022", "15/01/2022", "15/01/2022",
                      "15/01/2022"],
            "Date2": ["2023-01-20", "2023-01-15", "2023-01-10", "2022-01-15",
                      None],
            "days_diff": [370, 365, 360, 0, None]}
    )

    actual = helpers.days_between(
        input_df,
        d1="Date1",
        d2="Date2",
        d1_format="%d/%m/%Y",
        d2_format="%Y-%m-%d"
    )

    pd.testing.assert_frame_equal(actual, expected)


def test_days_between_formatsame():
    """
    Tests the days_between function, which calculates the number of days
    between two non-date type columns in a specified dataframe and populates
    a 'date_diff' column in that dataframe with the results.

    Tests dates with same format "%d/%m/%Y".

    """
    input_df = pd.DataFrame(
        {
            "Org": ["A10000", "B10000", "C10000", "D10000", "E10000"],
            "Date1": ["15/01/2022", "15/01/2022", "15/01/2022", "15/01/2022",
                      "15/01/2022"],
            "Date2": ["20/01/2023", "15/01/2023", "10/01/2023", "15/01/2022",
                      None]
        }
    )

    expected = pd.DataFrame(
        {
            "Org": ["A10000", "B10000", "C10000", "D10000", "E10000"],
            "Date1": ["15/01/2022", "15/01/2022", "15/01/2022", "15/01/2022",
                      "15/01/2022"],
            "Date2": ["20/01/2023", "15/01/2023", "10/01/2023", "15/01/2022",
                      None],
            "days_diff": [370, 365, 360, 0, None]}
    )

    actual = helpers.days_between(
        input_df,
        d1="Date1",
        d2="Date2",
        d1_format="%d/%m/%Y",
        d2_format="%d/%m/%Y"
    )

    pd.testing.assert_frame_equal(actual, expected)


def test_group_numeric_values():
    """
    Tests the group_numeric_value function, which creates a new column in
    the dataframe and add a new value based on the source field.
    """

    age_groups = {"<16": {1: 15},
                  "16-24": {16: 24},
                  "25-34": {25: 34},
                  "35-44": {35: 44},
                  "45-54": {45: 54},
                  "55-64": {55: 64},
                  "65-74": {65: 74},
                  "75+": {75: 120}
                  }

    input_df = pd.DataFrame(
        {
            "Age": [15, 16, 25, 35, 45, 55, 65, 75, 150],
        }
    )

    expected = pd.DataFrame(
        {
            "Age": [15, 16, 25, 35, 45, 55, 65, 75, 150],
            "Age_groups": ["<16", "16-24", "25-34", "35-44", "45-54",
                           "55-64", "65-74", "75+", "unknown"],
        }
    )

    source_field = "Age"
    group_name = "Age_groups"
    default_value = "unknown"
    group_info = age_groups

    actual = helpers.group_numeric_values(input_df,
                                          source_field,
                                          group_name,
                                          group_info,
                                          default_value)

    pd.testing.assert_frame_equal(actual, expected)


# --- Dates / time period functions ---
def test_get_year_range():
    """
    Tests that the get_year_range works as expected, which create list of year strings,
    given an end year and a number of years to go back.

    """
    end_year = "01APR2011"
    year_span_expected = {5: ["01APR2007", "01APR2008", "01APR2009", "01APR2010",
                              "01APR2011"],
                          2: ["01APR2010", "01APR2011"],
                          1: ["01APR2011"]}

    # Loop through year span and expected outputs and check they match actual
    for year_span, expected in year_span_expected.items():
        actual = helpers.get_year_range(end_year, year_span)

        assert expected == actual, f"""Expected values for {year_span} years don't match
            actual"""


def test_get_year_range_calendar():
    """
    Tests that the get_year_range works as expected, which create list of calendar year
    strings, given an end year and a number of years to go back.

    """
    end_year = "2011"
    year_span_expected = {5: ["2007", "2008", "2009", "2010", "2011"],
                          2: ["2010", "2011"],
                          1: ["2011"]}

    # Loop through year span and expected outputs and check they match actual
    for year_span, expected in year_span_expected.items():
        actual = helpers.get_year_range_calendar(end_year, year_span)

        assert expected == actual, f"""Expected values for {year_span} years don't match
            actual"""


def test_get_year_range_fy():
    """
    Tests that the get_year_range_fy works as expected, which creates list
    of financial year strings, given an end year and a number
    of years to go back.

    """
    end_year = "2011-12"
    year_span_expected = {5: ["2007-08", "2008-09", "2009-10", "2010-11", "2011-12"],
                          2: ["2010-11", "2011-12"],
                          1: ["2011-12"]}

    # Loop through year span and expected outputs and check they match actual
    for year_span, expected in year_span_expected.items():
        actual = helpers.get_year_range_fy(end_year, year_span)

        assert expected == actual, f"""Expected values for {year_span} years don't match
            actual"""


def test_convert_base_fyear():
    """
    Tests the reduce_fyear function, which reduces a financial year string in
    the format YYYY-YY by a given number of years.
    """

    input_value = "2021-22"

    expected = "2016-17"

    actual = helpers.convert_base_fyear(input_value,
                                        n_years=-5)

    assert actual == expected, f"""When checking convert_base_fyear expected to find
        {expected} but found {actual}"""


# --- Convert functions ---
def test_convert_number_units():
    """
    Tests the convert_number_units function, which converts numbers in a
    specified column to new units and adds it to dataframe
    e.g. 1,236,547 to thousands (1000) = 1,236.547.
    """

    input_df = pd.DataFrame(
        {
            "total": [1234567, 123, 0, None],
        }
    )

    expected = pd.DataFrame(
        {
            "total": [1234567, 123, 0, None],
            "total_thousands": [1234.567, 0.123, 0, None]}
    )

    actual = helpers.convert_number_units(
        df=input_df,
        new_column_name="total_thousands",
        col_to_convert="total",
        new_units=1000)

    pd.testing.assert_frame_equal(actual, expected)


def test_excel_cell_to_col_num():
    """
    Tests that the excel_cell_to_col_num function works as expected.

    """

    cells = ["A1", "D8", "AA1"]

    actual = []
    for cell in cells:
        a = helpers.excel_cell_to_col_num(cell)
        actual.append(a)

    expected = [1, 4, 27]

    assert actual == expected, f"""When checking excel_cell_to_col_num expected
        to find {expected} but found {actual}"""


def test_excel_col_to_df_col():
    """
    Tests that the excel_col_to_df_col function works as expected.

    """
    write_cell = "B10"
    cols = ["C", "E", "AA"]

    actual = []
    for col in cols:
        a = helpers.excel_col_to_df_col(col, write_cell)
        actual.append(a)

    expected = [1, 3, 25]

    assert actual == expected, f"""When checking excel_col_to_df_col expected
        to find {expected} but found {actual}"""


# Set the inputs for move_excel_cell
@pytest.mark.parametrize(
        ["cell", "row_change", "col_change", "expected"],
        [
            ("A1", 1, 0, "A2"),
            ("A1", 0, 1, "B1"),
            ("A1", 2, 2, "C3"),
            ("C10", -1, -1, "B9"),
            ("A1", 10, 10, "K11"),
            ("Z30", -20, -20, "F10"),
        ]
    )
def test_move_excel_cell(cell, row_change, col_change, expected):
    """
    Tests that the move_excel_cell function works as expected.
    """
    actual = helpers.move_excel_cell(cell,
                                     row_change,
                                     col_change)

    assert actual == expected, f"""When checking move_excel_cell function,
        expected to return {expected}, but found {actual}"""


# Set the inputs for move_excel_cell_error
@pytest.mark.parametrize(
        ["cell", "row_change", "col_change"],
        [
            ("A1", -1, 0),
            ("A1", 0, -1),
        ]
    )
def test_move_excel_cell_error(cell, row_change, col_change):
    """
    Tests that the move_excel_cell function works as expected when a column or row
    number less than 1 is returned (which would create a non-existent cell value).

    """
    # Test if a ValueError is raised when expected columns not present
    with pytest.raises(ValueError):
        helpers.move_excel_cell(cell,
                                row_change,
                                col_change)


def test_fyear_to_year_start_end():
    """
    Tests that the fyear_to_year_start_end function works as expected.

    """
    input_value = "2019-20"

    actual_start, actual_end = helpers.fyear_to_year_start_end(input_value)

    expected_start = datetime.strptime("2019-04-01", "%Y-%m-%d").date()
    expected_end = datetime.strptime("2020-03-31", "%Y-%m-%d").date()

    assert actual_start == expected_start, f"""When checking fyear_to_year_start_end
        expected to find {expected_start} but found {actual_start}"""
    assert actual_end == expected_end, f"""When checking fyear_to_year_start_end
        expected to find {expected_end} but found {actual_end}"""


def test_fyearstart_to_fyear():
    """
    Tests that the fyearstart_to_fyear function works as expected.

    """

    cells = ["01APR2021", "01APR2010", "01APR2008"]

    actual = []
    for cell in cells:
        a = helpers.fyearstart_to_fyear(cell)
        actual.append(a)

    expected = ["2021-22", "2010-11", "2008-09"]

    assert actual == expected


def test_hes_year_to_fyear():
    """
    Tests that the hes_year_to_fyear function works as expected.
    """

    input_df = pd.DataFrame(
        {
            "Financial_year": ["0001", "2021"],
            "Count": [200, 100],
        }
    )

    expected = pd.DataFrame(
        {
            "Financial_year": ["2000-01", "2020-21"],
            "Count": [200, 100],
        }
    )

    year_field = "Financial_year"
    actual = helpers.hes_year_to_fyear(input_df,
                                       year_field)

    pd.testing.assert_frame_equal(actual, expected)


def test_round_half_up():
    """
    Tests the round_half_up function, using various example of positive and
    negative numbers, with various decimal precision and on pd.DataFrame columns.

    """

    df_input = pd.DataFrame(
        {
            "column 1": [0.12, 1.23, 3.45, 10.11],
            "column 2": [-0.12, -1.23, -3.45, -10.11]
        }
    )

    df_expected = pd.DataFrame(
        {
            "column 1": [0.1, 1.2, 3.5, 10.1],
            "column 2": [-0.1, -1.2, -3.5, -10.1]
        }
    )

    df_actual = pd.DataFrame()
    df_actual["column 1"] = helpers.round_half_up(df_input["column 1"], 1)
    df_actual["column 2"] = helpers.round_half_up(df_input["column 2"], 1)

    pd.testing.assert_frame_equal(df_actual, df_expected)
    assert helpers.round_half_up(1.234, 2) == 1.23
    assert helpers.round_half_up(-1.234, 2) == -1.23
    assert helpers.round_half_up(2.675, 2) == 2.68
    assert helpers.round_half_up(-2.675, 2) == -2.68
    assert helpers.round_half_up(3.14159, 3) == 3.142
    assert helpers.round_half_up(-3.14159, 3) == -3.142
    assert helpers.round_half_up(0.5, 0) == 1
    assert helpers.round_half_up(-0.5, 0) == -1
    assert helpers.round_half_up(0, 2) == 0
    assert helpers.round_half_up(2.5, 0) == 3
    assert helpers.round_half_up(3.5, 0) == 4
    assert helpers.round_half_up(0.5, 1) == 0.5


# --- Reformat functions ---
def test_order_by_list():
    """
    Tests the order_by_list function, which orders a dataframe by a customer
    list based on a specified column within the dataframe.  Tested using region
    codes.
    """
    input_df = pd.DataFrame(
        {
            "Parent_Org_Code": ["A", "B", "D", "E", "F", "G", "H", "J", "K"],
            "Total": [10, 10, 20, 20, 30, 10, 50, 100, 50],
        }
    )

    expected = pd.DataFrame(
        {
            "Parent_Org_Code": ["A", "D", "B", "E", "F", "H", "G", "K", "J"],
            "Total": [10, 20, 10, 20, 30, 50, 10, 50, 100],
        }
    )

    actual = helpers.order_by_list(
        input_df,
        column="Parent_Org_Code",
        order=["A", "D", "B", "E", "F", "H", "G", "K", "J"],
    )

    pd.testing.assert_frame_equal(actual, expected)


# --- Replace functions ---
def test_replace_col_value():
    """
    Tests the replace_col_value function, create replaces all values within a
    column with another value.
    """

    input_df = pd.DataFrame(
        {
            "Screened": [100, 200, 100, 500, 800],
            "Non-op_diag_rate_invasive": [0, 1000, 5000, 250, 2000],
            "Non-op_diag_rate_non-invasive": [0, 2000, 2000, 500, 8000],
            "Assement_rate": [98.8, 67.8, 56.8, 100.0, 87.6]
        }
    )

    expected = pd.DataFrame(
        {
            "Screened": [100, 200, 100, 500, 800],
            "Non-op_diag_rate_invasive": [":", ":", ":", ":", ":"],
            "Non-op_diag_rate_non-invasive": [":", ":", ":", ":", ":"],
            "Assement_rate": [98.8, 67.8, 56.8, 100.0, 87.6]
        }
    )

    actual = helpers.replace_col_value(
        input_df,
        col_names=["Non-op_diag_rate_invasive", "Non-op_diag_rate_non-invasive"],
        replace_value=":",
    )

    pd.testing.assert_frame_equal(actual, expected)


def test_replace_nulls_multi_index():
    """
    Tests the replace_nulls_multi_index, replaces nulls in a multi-column
    index dataframe, based on user defined column names.
    """
    input_df = pd.DataFrame([[np.nan, 22.5, 9.5, 100, 30.3, np.nan],
                             [200, np.nan, 3.1, 300, np.nan, 2.5]])

    input_df.columns = [["Male", "Male", "Male", "Female", "Female", "Female"],
                        ["Count", "Percentage", "Rate",
                         "Count", "Percentage", "Rate"]]

    expected_df = pd.DataFrame([[np.nan, 22.5, 9.5, 100, 30.3, "z"],
                                [200, "z", 3.1, 300, "z", 2.5]])

    expected_df.columns = [["Male", "Male", "Male", "Female", "Female", "Female"],
                           ["Count", "Percentage", "Rate",
                            "Count", "Percentage", "Rate"]]

    # Expect the updated columns to be updated to object type
    expected_df["Female", "Percentage"] = expected_df["Female", "Percentage"
                                                      ].astype(object)
    expected_df["Female", "Rate"] = expected_df["Female", "Rate"].astype(object)
    expected_df["Male", "Percentage"] = expected_df["Male", "Percentage"].astype(object)
    expected_df["Male", "Rate"] = expected_df["Male", "Rate"].astype(object)

    actual_df = helpers.replace_nulls_multi_index(input_df,
                                                  columns=["Percentage", "Rate"],
                                                  replace_value="z")

    pd.testing.assert_frame_equal(actual_df, expected_df)


# --- Remove functions ---
def test_remove_rows():
    """
    Tests the remove rows function, which removes rows from dataframe where
    any column contains a specified value(s).
    """
    input_df = pd.DataFrame(
        {
            "BreakdownA": ["Total", "Group1", "Group2", "Group1", "Group2", "Group2"],
            "BreakdownB": ["Total", "Total", "Total", "Group1", "Group1", "Group2"],
            "MeasureA": [200, 100, 200, 100, 50, 100],
            "MeasureB": [450, 500, 300, 10, 20, 100],
        }
    )

    expected = pd.DataFrame(
        {
            "BreakdownA": ["Group2"],
            "BreakdownB": ["Group2"],
            "MeasureA": [100],
            "MeasureB": [100],
        }
    )

    actual = helpers.remove_rows(
        input_df,
        remove_values=["Total", "Group1"]
    )

    pd.testing.assert_frame_equal(actual.reset_index(drop=True),
                                  expected.reset_index(drop=True))


# --- Suppression functions ---
def test_round_column_to_base():
    """
    Tests the round_column_to_base function.
    """
    input_column = pd.Series([0, 1, 49, 149, 999, 1102, np.nan], name="column_to_round")

    actual = helpers.round_column_to_base(input_column, 100)

    expected = pd.Series([0, 0, 0, 100, 1000, 1100, np.nan], name="column_to_round")

    pd.testing.assert_series_equal(actual, expected)


def test_suppress_column():
    """
    Tests the suppress_column function.
    """
    input_column = pd.Series([0, 1, 4, 7, 8, 12, 16, 21, 101], name="to_suppress")

    actual = helpers.suppress_column(input_column)

    expected = pd.Series([0, "*", "*", "*", 10, 10, 15, 20, 100], name="to_suppress")

    pd.testing.assert_series_equal(actual, expected)


# --- Validation functions ---
def test_expected_column_check():
    """
    Tests that the expected_column_check function works as expected, which checks
    whether a dataframe contains the expected columns specified, and raises an
    error and aborts the process if it doesn't.

    """
    df_input = pd.DataFrame(
        {
            "Org code":   ["B1", "B1", "B2", "B2", "B3", "B3"],
            "Parent code": ["A1", "A1", "A2", "A2", "A3", "A3"],
            "Total":      [100, 200, 300, 400, 500, 600],
        }
    )

    df = df_input
    input_name = "Input data"
    expected_cols = ["Org_code", "Parent_code", "Total", "Population"]

    # Test if a ValueError is raised when expected columns not present
    with pytest.raises(ValueError) as excinfo:
        helpers.expected_column_check(df, input_name, expected_cols)

    # Test that the ValueError message raised contains expected values
    assert "Input data" in str(excinfo.value), "ValueError message not as expected"
    assert "Org_code" in str(excinfo.value), "ValueError message not as expected"
    assert "Parent_code" in str(excinfo.value), "ValueError message not as expected"
    assert "Population" in str(excinfo.value), "ValueError message not as expected"


def test_flag_outliers_percentiles():
    """
    Tests that the flag_outliers_percentiles function works as expected,
    which flags outlier values in a dataframe column based on the lower
    and upper percentiles specified e.g. 5th and 95th.

    """

    df_input = pd.DataFrame(
        {
            "Org_Code": ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10",
                         "A11", "A12", "A13", "A14", "A15", "A16", "A17", "A18", "A19",
                         "A20", "A21", "A22", "A23", "A24", "A25", "A26", "A27", "A28",
                         "A29", "A30"],
            "Coverage": [1.2, 2.3, 3.4, 4.5, 5.6, 6.7, 7.8, 8.9, 9.0, 10.1,
                         11.2, 12.3, 13.4, 14.5, 15.6, 16.7, 17.8, 18.9, 19.0,
                         20.1, 21.2, 22.3, 23.4, 24.5, 25.6, 26.7, 27.8, 28.9, 29.0,
                         30.1],
        }
    )

    df_expected = pd.DataFrame(
        {
            "Org_Code": ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10",
                         "A11", "A12", "A13", "A14", "A15", "A16", "A17", "A18", "A19",
                         "A20", "A21", "A22", "A23", "A24", "A25", "A26", "A27", "A28",
                         "A29", "A30"],
            "Coverage": [1.2, 2.3, 3.4, 4.5, 5.6, 6.7, 7.8, 8.9, 9.0, 10.1,
                         11.2, 12.3, 13.4, 14.5, 15.6, 16.7, 17.8, 18.9, 19.0,
                         20.1, 21.2, 22.3, 23.4, 24.5, 25.6, 26.7, 27.8, 28.9, 29.0,
                         30.1],
            "Outlier_Check": [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                              0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]
        }
    )

    df_actual = helpers.flag_outliers_percentiles(df_input, "Coverage", 5, 95)

    pd.testing.assert_frame_equal(df_actual, df_expected)


def test_flag_values_outsidelimits():
    """
    Tests the flag_values_outsidelimits function which flags values in a
    dataframe column outside the lower and upper limits specified.

    Tests the default value of include_limits = True, meaning the limit values
    are included in the check i.e. where value is less than or equal to lower limit or
    greater than or equal to upper limit.
    """

    df_input = pd.DataFrame(
        {
            "Org":        ["A", "B", "C", "D", "F", "G", "H", "I"],
            "YoY_Change": [-7,  -5,  -3,   0,   3,   5,   7,  None],
        }
    )

    df_expected = pd.DataFrame(
        {
            "Org":        ["A", "B", "C", "D", "F", "G", "H", "I"],
            "YoY_Change": [-7,  -5,  -3,   0,   3,   5,   7,  None],
            "BreachFlag": ["Y", "Y", "N", "N", "N", "Y", "Y", "N"]
        }
    )

    df_actual = helpers.flag_values_outsidelimits(
        df=df_input,
        col_to_check="YoY_Change",
        lower_limit=-5,
        upper_limit=5)

    pd.testing.assert_frame_equal(df_actual, df_expected)


def test_flag_values_outsidelimits_includefalse():
    """
    Tests the flag_values_outsidelimits function which flags values in a
    dataframe column outside the lower and upper limits specified.

    Tests where include_limits = False, meaning the limit values
    are not included in the check i.e. where value is less than the lower limit or
    greater than the upper limit.
    """

    df_input = pd.DataFrame(
        {
            "Org":        ["A", "B", "C", "D", "F", "G", "H", "I"],
            "YoY_Change": [-7,  -5,  -3,   0,   3,   5,   7,  None],
        }
    )

    df_expected = pd.DataFrame(
        {
            "Org":        ["A", "B", "C", "D", "F", "G", "H", "I"],
            "YoY_Change": [-7,  -5,  -3,   0,   3,   5,   7,  None],
            "BreachFlag": ["Y", "N", "N", "N", "N", "N", "Y", "N"]
        }
    )

    df_actual = helpers.flag_values_outsidelimits(
        df=df_input,
        col_to_check="YoY_Change",
        lower_limit=-5,
        upper_limit=5,
        include_limits=False)

    pd.testing.assert_frame_equal(df_actual, df_expected)


def test_invalid_row_check_error():
    """
    Tests that the invalid_row_check function works as expected, which
    checks for invalid rows in a DataFrame based on condition specified,
    then outputs those rows to the .csv file specified by 'output_path'
    and prints a message to the user.

    Tests for cases where validation type = 'error'.

    """
    df_input = pd.DataFrame(
        {
            "Org_code":   ["B1", "B1", "B2", "B2", "B3", "B3"],
            "Parent_code": ["A1", "A1", "A2", "A2", "A3", "A3"],
            "Total":      [100, 200, 300, 400, 500, 600],
            "Population": [np.nan, 2000, 3000, np.nan, 4000, 5000]
        }
    )

    df_expected = pd.DataFrame(
        {
            "Org_code": ["B1", "B2"],
            "Parent_code": ["A1", "A2"],
        }
    )

    df = df_input
    val_type = "error"
    invalid_condition = "Population.isnull()"
    val_groups = ["Org_code", "Parent_code"]
    output_file = "test_invalid_row_check_error.csv"
    output_path = param.VALID_DIR / output_file
    invalid_message = f"Population data could not be assigned to orgs in {output_file}"

    # Test if a ValueError is raised
    with pytest.raises(ValueError) as excinfo:
        helpers.invalid_row_check(df, val_type, invalid_condition, val_groups,
                                  output_path, invalid_message)

    # Test that the ValueError message raised is as expected
    assert "Population data" in str(excinfo.value), "ValueError message not as expected"

    # Check that outputted file exists
    assert os.path.exists(output_path), f"{output_file} doesn't exist in output folder"

    # Import outputted .csv file and check it's as expected
    df_actual = pd.read_csv(output_path)

    pd.testing.assert_frame_equal(df_actual.reset_index(drop=True),
                                  df_expected.reset_index(drop=True))

    # Delete outputted test file
    os.remove(output_path)


def test_invalid_row_check_warning():
    """
    Tests that the invalid_row_check function works as expected, which
    checks for invalid rows in a DataFrame based on condition specified,
    then outputs those rows to the .csv file specified by 'output_path'
    and prints a message to the user.

    Tests for cases where validation type = 'warning'.

    """
    df_input = pd.DataFrame(
        {
            "Org_code":   ["B1", "B1", "B2", "B2", "B3", "B3"],
            "Parent_code": ["A1", "A1", "A2", "A2", "A3", "A3"],
            "Total":      [100, 200, 300, 400, 500, 600],
            "Population": [np.nan, 2000, 3000, np.nan, 4000, 5000]
        }
    )

    df_expected = pd.DataFrame(
        {
            "Org_code": ["B1", "B2"],
            "Parent_code": ["A1", "A2"],
        }
    )

    df = df_input
    val_type = "warning"
    invalid_condition = "Population.isnull()"
    val_groups = ["Org_code", "Parent_code"]
    output_file = "test_invalid_row_check_warning.csv"
    output_path = param.VALID_DIR / output_file
    invalid_message = f"Population data could not be assigned to orgs in {output_file}"

    # Test if a warning is produced
    with pytest.warns() as warninfo:
        helpers.invalid_row_check(df, val_type, invalid_condition, val_groups,
                                  output_path, invalid_message)

    # Test that the warning message raised is as expected
    assert "Population data" in str(
        warninfo[0].message), "Warning message not as expected"

    # Check that outputted file exists
    assert os.path.exists(output_path), f"{output_file} doesn't exist in output folder"

    # Import outputted .csv file and check that data is as expected
    df_actual = pd.read_csv(output_path)

    pd.testing.assert_frame_equal(df_actual.reset_index(drop=True),
                                  df_expected.reset_index(drop=True))

    # Delete outputted test file
    os.remove(output_path)


def test_invalid_row_check_output_limit():
    """
    Tests that the invalid_row_check function works as expected, which
    checks for invalid rows in a DataFrame based on condition specified,
    then outputs those rows to the .csv file specified by 'output_path'
    and prints a message to the user.

    Tests for cases where an output_limit value has been provided.

    """
    df_input = pd.DataFrame(
        {
            "Org_code":   ["B1", "B1", "B2", "B2", "B3", "B3"],
            "Parent_code": ["A1", "A1", "A2", "A2", "A3", "A3"],
            "Total":      [100, 200, 300, 400, 500, 600],
            "Population": [np.nan, 2000, 3000, np.nan, 4000, 5000]
        }
    )

    df_expected = pd.DataFrame(
        {
            "Org_code":   ["B1"],
            "Parent_code": ["A1"],
            "Total":      [100],
            "Population": [np.nan]
        }
    )

    df = df_input
    val_type = "error"
    invalid_condition = "Population.isnull()"
    val_groups = None
    output_file = "test_invalid_row_check_limit.csv"
    output_path = param.VALID_DIR / output_file
    invalid_message = f"Population data could not be assigned to orgs in {output_file}"
    output_limit = 1

    # Test if a ValueError is raised
    with pytest.raises(ValueError):
        helpers.invalid_row_check(df, val_type, invalid_condition, val_groups,
                                  output_path, invalid_message, output_limit)

    # Check that outputted file exists
    assert os.path.exists(output_path), f"{output_file} doesn't exist in output folder"

    # Import outputted .csv file and check it's as expected
    df_actual = pd.read_csv(output_path)

    pd.testing.assert_frame_equal(df_actual.reset_index(drop=True),
                                  df_expected.reset_index(drop=True),
                                  check_dtype=False)

    # Delete outputted test file
    os.remove(output_path)


class TestValidNHSNumber:
    """
    Test class for helpers.valid_nhsnumber.
    """
    case_1_invalid_lengthnot10 = (
        123456789,
        False,
        """
        Did not return invalid flag value when NHS number length is not 10
        """
    )
    case_2_invalid_notnumeric = (
        "A123456789",
        False,
        """
        Did not return invalid flag value when NHS number
        contained non-numeric characters
        """
    )
    case_3_invalid_list = (
        111111111,
        False,
        """
        Did not return invalid flag value when NHS number
        was in list of invalid numbers
        """
    )
    case_4_invalid_checkdigit = (
        1234567891,
        False,
        """
        Did not return invalid flag value when NHS number
        contained invalid check digit
        """
    )
    case_5_valid_integer = (
        1234567881,
        True,
        """
        Did not return valid flag value when NHS number
        passed other checks and is an integer
        """
    )
    case_6_valid_string = (
        "1234567881",
        True,
        """
        Did not return valid flag value when NHS number
        passed other checks and is a string
        """
    )
    case_7_valid_spaces = (
        "123 456 7881",
        True,
        """
        Did not return valid flag value when NHS number
        passed other checks and is a string with spaces
        """
    )

    # Set cases to test for with valid_nhsnumber function
    @pytest.fixture(params=[
        case_1_invalid_lengthnot10,
        case_2_invalid_notnumeric,
        case_3_invalid_list,
        case_4_invalid_checkdigit,
        case_5_valid_integer,
        case_6_valid_string,
        case_7_valid_spaces,
        ])
    def valid_nhsnumber_fixture(self, request):
        return request.param

    def test_valid_nhsnumber(self, valid_nhsnumber_fixture):
        """
        Tests for valid_nhsnumber which checks whether an NHS number
        is valid based on a set number of critera.

        Case 1 - Length not 10 (invalid)
        Case 2 - Contains non-numeric characters (invalid)
        Case 3 - In invalid list of NHS numbers (invalid)
        Case 4 - Check digit not as expected (invalid)
        Case 5 - Passes checks and is an integer (valid)
        Case 6 - Passes checks and is a string (valid)
        Case 7 - Passes checks and is a string with spaces (valid)
        """
        nhs_number, expected, message = valid_nhsnumber_fixture
        actual = helpers.valid_nhsnumber(nhs_number)
        assert actual == expected, message


# Set the test data for the first_ranked_within_group function
@pytest.mark.parametrize(
    ["df_input", "group_by", "order_by", "ascending", "df_expected"],
    [
        # Case 1
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [1, 2, 3, 4, 5, 6],
                "ORD_MEAS_COLUMN2": [7, 8, 9, 10, 11, 12],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            True,
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "b"],
                "GROUP_COLUMN2": ["c", "d"],
                "ORD_MEAS_COLUMN1": [1, 4],
                "ORD_MEAS_COLUMN2": [7, 10],
            }),
        ),
        # Case 2
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [1, 2, 3, 4, 5, 6],
                "ORD_MEAS_COLUMN2": [7, 8, 9, 10, 11, 12],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            False,
            pd.DataFrame({
                "GROUP_COLUMN1": ["b", "a"],
                "GROUP_COLUMN2": ["d", "c"],
                "ORD_MEAS_COLUMN1": [6, 3],
                "ORD_MEAS_COLUMN2": [12, 9],
            }),
        ),
        # Case 3
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [1, 2, 3, 4, 5, 6],
                "ORD_MEAS_COLUMN2": [7, 8, 9, 10, 11, 12],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            [False, True],
            pd.DataFrame({
                "GROUP_COLUMN1": ["b", "a"],
                "GROUP_COLUMN2": ["d", "c"],
                "ORD_MEAS_COLUMN1": [6, 3],
                "ORD_MEAS_COLUMN2": [12, 9],
            }),
        ),
        # Case 4
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [1, 1, 2, 3, 3, 4],
                "ORD_MEAS_COLUMN2": [5, 6, 6, 8, 7, 7],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            True,
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "b"],
                "GROUP_COLUMN2": ["c", "d"],
                "ORD_MEAS_COLUMN1": [1, 3],
                "ORD_MEAS_COLUMN2": [5, 7],
            }),
        ),
        # Case 5
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [2, 1, 2, 4, 3, 4],
                "ORD_MEAS_COLUMN2": [5, 6, 6, 8, 7, 7],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            False,
            pd.DataFrame({
                "GROUP_COLUMN1": ["b", "a"],
                "GROUP_COLUMN2": ["d", "c"],
                "ORD_MEAS_COLUMN1": [4, 2],
                "ORD_MEAS_COLUMN2": [8, 6],
            }),
        ),
        # Case 6
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [1, 2, 2, 4, 3, 4],
                "ORD_MEAS_COLUMN2": [5, 5, 6, 8, 7, 7],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            [False, True],
            pd.DataFrame({
                "GROUP_COLUMN1": ["b", "a"],
                "GROUP_COLUMN2": ["d", "c"],
                "ORD_MEAS_COLUMN1": [4, 2],
                "ORD_MEAS_COLUMN2": [7, 5],
            }),
        ),
        # Case 7
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "a", "b", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "c", "d", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [None, 1, 1, 1, 2, 2, 2, None],
                "ORD_MEAS_COLUMN2": [3, 3, 4, None, None, 5, 6, 6],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            True,
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "b"],
                "GROUP_COLUMN2": ["c", "d"],
                "ORD_MEAS_COLUMN1": [1, 2],
                "ORD_MEAS_COLUMN2": [3, 5],
            }),
        ),
        # Case 8
        (
            pd.DataFrame({
                "GROUP_COLUMN1": ["a", "a", "a", "a", "b", "b", "b", "b"],
                "GROUP_COLUMN2": ["c", "c", "c", "c", "d", "d", "d", "d"],
                "ORD_MEAS_COLUMN1": [None, None, None, None, 2, 2, 2, None],
                "ORD_MEAS_COLUMN2": [3, 3, 4, None, None, 5, 6, 6],
            }),
            ["GROUP_COLUMN1", "GROUP_COLUMN2"],
            ["ORD_MEAS_COLUMN1", "ORD_MEAS_COLUMN2"],
            False,
            pd.DataFrame({
                "GROUP_COLUMN1": ["b", "a"],
                "GROUP_COLUMN2": ["d", "c"],
                "ORD_MEAS_COLUMN1": [2, None],
                "ORD_MEAS_COLUMN2": [6, 4],
            }),
        ),
    ]
)
def test_first_ranked_within_group(df_input, group_by, order_by, ascending,
                                   df_expected):
    """
    Tests for first_ranked_within_group.

    Cases:
        1. Ascending
        2. Descending
        3. Mixed ascending / descending
        4. Ascending with value overlaps
        5. Descending with value overlaps
        6. Mixed ascending / descending with value overlaps
        7. Ascending with nulls
        8. Descending with nulls (one record with only nulls)
    """
    df_actual = helpers.first_ranked_within_group(df_input, group_by,
                                                  order_by, ascending)
    df_compare = df_actual.compare(df_expected)
    print(df_compare)
    assert df_compare.empty, "DataFrames were different"
