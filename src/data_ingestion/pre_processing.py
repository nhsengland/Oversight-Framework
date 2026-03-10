"""
Contains the pre-processing (data preparation) applied to source data prior to
any outputs being created.

"""
import pandas as pd
import logging
import parameters as param


def pre_process_data(df, metric_list):
    """
    Apply pre-processing to the data. Checks are carried out to print warnings about
    metrics in the data not in the metric list and metrics in the metric list but not the
    data.
    A warning is printed if there are obsolete trusts in the data.
    Columns for the domain and sub-domain are created.
    For each metric, the data with the maximum date are selected.
    Ambulance waiting times are converted from seconds to minutes.
    Any non-scoring metrics are dropped.

    Parameters
    ----------
    df : pandas.DataFrame
        Dataframe containing the imported asset data.
    metric_list : dict of str: list
        Dictionary where the key is the domain name and the value is a list
        of metrics in that domain.

    Returns
    -------
    df_filtered : pandas.DataFrame
        DataFrame with pre-processing applied.
    """
    logging.info("Applying pre-processing steps to asset data")

    # Get list of pre-scored metrics and the OF0 equivalents
    pre_scored_metrics = param.PRE_SCORED_METRICS
    pre_scored_value_metrics = [item.replace("OF1", "OF0")
                                for item in pre_scored_metrics]

    # Flatten all values from the dictionary and filter to input metircs
    dict_values = {
        v
        for values in metric_list.values()
        for v in values
        if (v.startswith("OF0") or v in {"OF5004", "OF5007"} or v in pre_scored_metrics)
        and v not in pre_scored_value_metrics
    }

    # Check values in DataFrame not in dictionary
    values_not_in_dict = df[~df["metricID"].isin(dict_values)]["metricID"].tolist()

    # Check values in dictionary not in DataFrame
    values_in_df = set(df["metricID"])
    values_in_dict_not_in_df = list(dict_values - values_in_df)

    # Output the unmatched values
    print("Values in DataFrame not in metric list:", values_not_in_dict)
    print("Values in metric list not in DataFrame:", values_in_dict_not_in_df)

    # Add column for domain name
    value_to_key = {v: k for k, vals in metric_list.items() for v in vals}
    df["DomainName"] = df["metricID"].map(value_to_key)

    # Add column for sub-domain name
    domain_list = param.TRUST_DOMAIN_LIST
    domain_value_to_key = {v: k for k, vals in domain_list.items() for v in vals}
    df["SubDomainName"] = df["metricID"].map(domain_value_to_key)

    # Select the max date per metric, then filter dataframe on that
    # If an org doesn't have the max date, it will be excluded from the analysis
    df = df[df["ReportingDate"] == df.groupby("metricID")["ReportingDate"]
            .transform("max")].copy()

    # Check for any merged organisations in the latest data
    merged_orgs = param.MERGED_TRUSTS
    merged_in_data = df[df["providerCode"].isin(merged_orgs)]["providerCode"].unique()

    # Output list of merged organisations still in the data
    print("Merged organisations that shouldn't be in data':", merged_in_data)

    # Convert ambulance wait times (OF0017) from seconds to minutes
    df.loc[df["metricID"] == "OF0017", "value"] = df["value"] / 60

    # Drop any non-scoring metrics from the data
    non_score_ids = param.NON_SCORING_METRICS_TO_DROP
    df_filtered = df[~df["metricID"].isin(non_score_ids)]

    return df_filtered


def add_reporting_dates(df_trust_proc, df_metric_dates):
    """
    Replace the reporting dates provided in the source data with a reporting date column
    that applies to the time-period the data was collected for.

    Parameters
    ----------
    df_trust_proc : pandas.DataFrame
            Dataframe containing the main dataset
    df_metric_dates : pandas.DataFrame
            Dataframe containing the reporting dates to be appended.

    Returns
    -------
    df_trust_proc : pandas.DataFrame
            Dataframe with full dataset is returned, with updated reporting date column.
    """
    logging.info("Applying reporting dates to asset data")

    # drop 'description' column as not needed for merge
    df_metric_dates = df_metric_dates[["metricID", "ReportingDate"]]

    # drop 'reporting period' column from df_trust_proc as to be replaced
    df_trust_proc = df_trust_proc.drop("ReportingDate", axis=1)

    # Append metric dates. Replace reporting data with the metric date column
    df_trust_proc = (pd.merge(df_trust_proc, df_metric_dates.set_index("metricID"),
                              left_on="metricID", right_index=True,
                              how="left"))
    return df_trust_proc


def add_metric_units(df_trust_proc, df_metric_units):
    """
    Add a column for the units for each metric.

    Parameters
    ==========
    df_trust_proc : pandas.DataFrame
            Dataframe containing the main dataset
    df_metric_units : pandas.DataFrame
            Dataframe containing the metric units column to be appended.

    Returns
    -------
    df_trust_proc : pandas.DataFrame
            Dataframe with full dataset is returned, with metric units column added.
    """
    logging.info("Applying reporting units to asset data")

    # Drop 'description' columns as not needed for merge
    df_metric_units = df_metric_units[["metricID", "Units"]]

    # Append metric units
    df_trust_proc = (pd.merge(df_trust_proc, df_metric_units.set_index("metricID"),
                              left_on="metricID", right_index=True,
                              how="left"))
    return df_trust_proc


def calculate_median_and_quartiles(df):
    """
    Creates a dataframe containing the median, lower quartile and upper
    quartile for each metric within the input dataframe.

    Parameters
    ----------
    df : pandas.DataFrame

    Returns
    -------
    df_stats : pandas.DataFrame
        Dataframe with median, lower quartile and upper quartile values calculated for
        each metric in the input dataframe.

    """

    # Filter to only value metrics (i.e. starting with OF0)
    df = df[(df["metricID"].str.startswith("OF0"))]

    # Create grouping by metricID and value
    grouped = df.groupby(["metricID", "Trust_type"])["value"]

    # Calculate median, lower quartile and upper quartile
    df_stats = grouped.agg([
        ("Median_value", "median"),
        ("Lower_quartile", lower_quartile),
        ("Upper_quartile", upper_quartile)
    ]).reset_index()

    return df_stats


def lower_quartile(series):
    """
    Calculate lower quartile for any input series
    """
    return series.quantile(0.25)


def upper_quartile(series):
    """
    Calculate upper quartile for any input series
    """
    return series.quantile(0.75)
