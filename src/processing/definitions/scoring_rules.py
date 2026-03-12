"""
Contains the metric scoring rules to be applied to value metrics.

"""

import pandas as pd
import numpy as np
import parameters as param
from src.utils import helpers

# These functions combine the different NHS Operating Framework scoring methodologies
# (even quartile, target and tertile, floor and tertile and bespoke) to create a trust
# level file with all newly derived 'OF1' scored metrics and their underlying OF0 value
# equivalents


def derive_metric_scores_trust(df_trust, df_trust_type):
    """
    This function derives all ranking scores for metrics within the provider dataframe.
    Derived metrics using these Python scoring functions can be identified in the
    resulting dataframe as starting in 'OF1'.

    Parameters
    ----------
    df_trust : pandas.DataFrame
        Dataframe containing provider metrics.
    df_trust_type : pandas.DataFrame
        Dataframe containing trust code and type.

    Returns
    -------
    df_sorted : pandas.DataFrame
        Dataframe containing original value metrics (starting with OF0)
        and equivalent ranking score metrics (starting OF1). The dataframe
        is sorted by metricID and provider code
    """

    # Create even metric rankings where lower values are better
    df_even_lower = calculate_even_quartile_scores(df_trust, "value", "metricID",
                                                   "Trust_type",
                                                   metricids=param.TRUST_EVEN_QUART_LOWER,
                                                   metricids_orgtype=param.TRUST_SCORE_BY_TYPE,
                                                   ascending=True)

    # Create even metric rankings where higher values are better
    df_even_higher = calculate_even_quartile_scores(df_trust, "value", "metricID",
                                                    "Trust_type",
                                                    metricids=param.TRUST_EVEN_QUART_HIGHER,
                                                    metricids_orgtype=param.TRUST_SCORE_BY_TYPE,
                                                    ascending=False)

    # Create target and even tertile scores
    df_target_tertiles = calculate_target_and_tertile_scores(df_trust, "metricID",
                                                             "value",
                                                             metricids=param.TRUST_TARGET_TERTILE,
                                                             thresholds=param.TRUST_TARGET_TERTILE_THRESHOLD)

    # Create floor and even tertile scores
    df_floor = calculate_floor_and_tertile_scores(df_trust, "metricID", "value",
                                                  metricids=param.TRUST_THRESHOLD_NOT_MET_TERTILES,
                                                  thresholds=param.TRUST_THRESHOLD_NOT_MET_TERTILES_THRESHOLD)

    # Create bespoke scores
    df_bespoke = create_bespoke_trust_scores(df_trust,
                                             metricids=param.TRUST_BESPOKE_METRICS)

    # Create HCAI override scores
    df_hcai_override = calculate_override_hcai_score(df_trust)

    # Append all dataframes together
    df_scored = pd.concat([df_trust, df_even_lower, df_even_higher,
                           df_target_tertiles, df_floor, df_bespoke,
                           df_hcai_override], ignore_index=True)

    # Sort by metric code and organisation code
    df_sorted = (df_scored.sort_values(by=["metricID", "providerCode"],
                                       ascending=[True, True]))

    return df_sorted


def derive_summary_scores_trust(df, df_trust_type):
    """
    This function applies all the summary scores to the data, creating the domain score
    and segments as well as the combined scores where needed. It also creates the final
    segment score with the financial override applied.

    Parameters
    ----------
    df : pd.DataFrame
        The dataframe containing all the scored metrics used to create the summary
        metrics.
    df_trust_type : pd.DataFrame
        The dataframe containing the trust type reference data.

    Returns
    -------
    df_segment_scored : pd.DataFrame
        A dataframe containing all the scored metrics as well as the summary metrics.

    """
    # Drop columns that are not required
    df = df.drop(columns=["providerName", "Trust_type",
                          "Trust_subtype", "Region"])

    # Derive combined HCAI metric that is needed to calculate average metric score
    df_hcai = create_combined_hcai_score(df)

    # Append to dataframe
    df_hcai_inc = pd.concat([df, df_hcai], ignore_index=True)

    # Derive combined finance score
    df_finance = create_combined_finance_score(df_hcai_inc)

    # Append to dataframe
    df_fin_inc = pd.concat([df_hcai_inc, df_finance], ignore_index=True)

    # Append domain summary scores
    df_sub_comp = create_domain_summary_scores(df_fin_inc)

    # Create quartiled segments for each domain
    df_sub_comp_seg = create_domain_quartiles(df_sub_comp)

    # Derive average metric score metric
    df_avg = create_average_metric_score(df_fin_inc)

    # Append dataframes in order to create segments
    df_scores = pd.concat([df_fin_inc, df_sub_comp, df_sub_comp_seg,
                           df_avg], ignore_index=True)

    # Create pre-adjusted segment rank from average metric score
    df_pre_seg = create_overall_segment_score_preadjustment(df_scores)

    # Append df_pre_seg to dataframe
    df_score_pre_seg = pd.concat([df_scores, df_pre_seg], ignore_index=True)

    # Create final adjusted overall segment with finance adjustment applied
    df_adj_seg = create_final_overall_segment_score(df_score_pre_seg)

    # Append final adjusted overall segment to dataframe
    df_segment_scored = pd.concat([df_score_pre_seg, df_adj_seg], ignore_index=True)

    # Step removed as score as RSP is no longer included in the oversight framework
    # Create RSP override segments
    # df_rsp_seg = create_rsp_override_final_segment_metric(df_segment_scored)

    # Step removed as score as RSP is no longer included in the oversight framework
    # Append RSP segment to dataframe
    # df_all_segments = pd.concat([df_segment_scored, df_rsp_seg], ignore_index=True)

    # Append trust type in case needed for any additional processing
    df_all_segments = (pd.merge(df_segment_scored, df_trust_type.set_index("Org_code"),
                                left_on="providerCode", right_index=True,
                                how="left"))

    # Create rank for domain and overall metrics
    df_all_segments = rank_domain_and_finalsegment_metrics(df_all_segments)

    # Create rank for final adjusted overall segment (OF5000)
    df_all_segments = rank_overall_segment_score(df_all_segments)

    # Populate ranks for OF0 value metrics
    df_all_segments = append_value_ranks_to_df(df_all_segments)

    return df_all_segments


# The following functions have been created to apply each of the scoring methodologies
# used within NHS Oversight Framework (even quartiles, target and even tertiles,
# floor and even tertiles and bespoke).  Metric lists within the parameters file
# determine the methodology to apply to metrics.


def calculate_even_quartile_scores(df, value_column, metricid_column,
                                   orgtype_column=None, metricids=None,
                                   metricids_orgtype=None, ascending=True):
    """
    This function applies the even quartile scoring methodology to a dataframe for any
    given set of metricIDs - these are defined in the parameters file and separate lists
    will be required depending on whether values should be ranked ascending or
    descending.

    Where metrics are ranked for lower values receiving higher scores, the ascending
    parameter should be set to True. Where higher values should receive higher scores
    the ascending parameter should be set to False.

    If the orgtype_column and metricids_orgtype parameters are provided, metrics are
    scored separately for each organisation type. Rankings are always created separately
    for each organisation type.

    The function returns a dataframe in the format of the original input dataframe where
    the newly ranked scores are presented in the value column and the metricID is updated
    to start with OF1 - this is so that the returned dataframe can be appended to the
    original dataframe in later steps and the new metricID will help to identify that
    these records are the Python derived score values.

    Parameters
    ----------
    df : pandas.DataFrame
    value_column : Name of the column in the input dataframe containing score values to
                   rank (string)
    metricid_column : str
        Name of the column in the input dataframe containing metricIDs.
    orgtype_column : str
        Name of the column in the input dataframe containing organisation type.
    metricids : list
        List of the metricIDs to rank - these lists should be defined in the
        parameters file and separate lists are required for ICBs and providers
        and then according to whether the ranking should be applied in ascending
        or descending order.
    metricids_orgtype : list
        List of metricIDs to score separately for each organisation type.
    ascending : bool
        Boolean flag to identify whether values should be sorting ascending
        (ascending=True) or descending (ascending=False) before ranking. The
        default is True.

    Raises
    ------
    ValueError
        An error will be raised if the function isn't provided with a list of metricIDs
        to score.

    Returns
    -------
    df_filtered : pandas.DataFrame
        Dataframe where the newly created scores are presented in the value column and
        the metricID is updated to start with OF1.

    """
    # Raise an error if the function isn't provided with a list of metricIDs to score
    # The list of metricIDs should be defined in the parameters file
    if metricids is None:
        raise ValueError("You must provide a list of metric IDs.")

    # Filter dataframe to just even quartile metrics and create a copy
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Initialize Score column with NaNs
    df_filtered["Score"] = np.nan

    # Loop through each metric id in the parameters list and create rank scores
    for metricid in metricids:

        # Get the list of organisation types (which could differ by metric)
        if orgtype_column is not None:
            all_org_types = (df_filtered[df_filtered[metricid_column] == metricid]
                             [orgtype_column].unique())

        # Create flag showing whether metric is scored by organisation type or not
        if metricid in metricids_orgtype:
            rank_by_type = True
        else:
            rank_by_type = False

        # Loop through to create the ranking by org type
        for org_type in all_org_types:
            metric_mask_rank = ((df_filtered[metricid_column] == metricid)
                                & (df_filtered[orgtype_column] == org_type))
            metric_values = df_filtered.loc[metric_mask_rank, value_column]
            # Identify non-null values
            non_null_mask_rank = metric_values.notnull()
            non_null_values = metric_values[non_null_mask_rank].values

            # Apply ascending or descending ranking using pandas `.rank()`
            if ascending:
                ranks_for_output = pd.Series(non_null_values).rank(method="min",
                                                                   ascending=True).values
            else:
                ranks_for_output = pd.Series(non_null_values).rank(method="min",
                                                                   ascending=False).values
            # Then apply if the score is calculated by org type
            if rank_by_type:
                # Mask to filter rows for the current metricid and org type
                metric_mask = ((df_filtered[metricid_column] == metricid)
                               & (df_filtered[orgtype_column] == org_type))
            else:
                # Mask to filter rows for the current metricid
                metric_mask = df_filtered[metricid_column] == metricid

            # Filter rows using mask
            metric_values = df_filtered.loc[metric_mask, value_column]
            # Identify non-null values
            non_null_mask = metric_values.notnull()
            non_null_values = metric_values[non_null_mask].values

            # Apply ascending or descending ranking using pandas `.rank()`
            if ascending:
                ranks = pd.Series(non_null_values).rank(method="min",
                                                        ascending=True).values
            else:
                ranks = pd.Series(non_null_values).rank(method="min",
                                                        ascending=False).values

            count = len(non_null_values)
            if count > 0:
                max_rank = np.max(ranks)

            # Avoid division by zero
            if max_rank > 1:
                metric_scores = 1 + (ranks - 1) * (4 - 1) / (max_rank - 1)
            else:
                metric_scores = np.zeros_like(ranks)

            # Assign scores and ranks back to the correct rows in the DataFrame
            df_filtered.loc[metric_mask[metric_mask].index,
                            "Score"] = pd.Series(metric_scores,
                                                 index=non_null_mask[non_null_mask]
                                                 .index)

            df_filtered.loc[metric_mask_rank[metric_mask_rank].index,
                            "Rank"] = pd.Series(ranks_for_output,
                                                index=non_null_mask_rank
                                                [non_null_mask_rank].index)

    # Update metricID to replace 3rd character with 1 to identify metric ranked scores
    df_filtered["metricID"] = (df_filtered["metricID"].str.replace(r"^OF0", "OF1",
                                                                   regex=True))

    # Update values with Score and then drop the Score field as this won't be
    # needed to later append to main dataframe
    df_filtered["value"] = df_filtered["Score"]
    df_filtered = df_filtered.drop(columns=["Score"])

    return df_filtered


def create_bespoke_trust_scores(df, metricids):
    """
    Score metrics which do not have one of the standard scoring methodologies.

    Parameters
    ----------
    df : pandas.DataFrame
    metricids : list
        List of the metricIDs to score.

    Raises
    ------
    ValueError
        An error will be raised if the function isn't provided with a list of metricIDs
        to score.

    Returns
    -------
    df : pandas.DataFrame
        Dataframe where the newly created scores are presented in the value column and
        the metricID is updated to start with OF1.

    """

    # Raise an error if the function isn't provided with a list of metricIDs to score
    # The list of metricIDs should be defined in the parameters file
    if metricids is None:
        raise ValueError("You must provide a list of metric IDs.")

    # Filter to list of metrics to score
    df = df[df["metricID"].isin(metricids)].copy()

    # Create Planned surplus/deficit (OF0079) based scores
    df.loc[(df["metricID"] == "OF0079") & (df["value"] >= -0.005), "Score"] = 1
    df.loc[(df["metricID"] == "OF0079") & (df["value"] < -0.005)
           & (df["value"] > -1.0), "Score"] = 2
    df.loc[(df["metricID"] == "OF0079") & (df["value"] <= -1.0)
           & (df["value"] >= -2.0), "Score"] = 3
    df.loc[(df["metricID"] == "OF0079") & (df["value"] < -2.0), "Score"] = 4

    # Create Variance year-to-date to financial plan (OF0081) based scores
    df.loc[(df["metricID"] == "OF0081") & (df["value"] >= 0), "Score"] = 1
    df.loc[(df["metricID"] == "OF0081") & (df["value"] < 0)
           & (df["value"] > -0.5), "Score"] = 2
    df.loc[(df["metricID"] == "OF0081") & (df["value"] <= -0.5)
           & (df["value"] >= -1.0), "Score"] = 3
    df.loc[(df["metricID"] == "OF0081") & (df["value"] < -1.0), "Score"] = 4

    # Add rank for metricIDs
    for metric in metricids:
        df.loc[df["metricID"] == metric, "Rank"] = (
            df[df["metricID"] == metric]
            .groupby("Trust_type")["value"]
            .rank(method="min", ascending=False))

    # Update metric id to create a new ID beginning with OF1 - this is required
    # for when the data is appended back to the original dataframe in the
    # function derive_ranking_scores_trust
    df["metricID"] = (df["metricID"].str.replace(r"^OF0", "OF1", regex=True))

    # Update value with Score and then drop the Score field as this won't be
    # needed to later append to main dataframe
    df["value"] = df["Score"]
    df = df.drop(columns=["Score"])

    return df


def calculate_target_and_tertile_scores(df, metricid_column, values_col,
                                        metricids, thresholds,
                                        orgtype_column="Trust_type"):
    """
    This function applies the target and even tertiles methodology.
    Where a target is met or exceeded the organisation receives a score of 1.
    All remaining values are scored by even tertiles based on how
    far from the target they are (furthest from target received a score of
    4). If there are ties, these get the same score and rank (the minimum).

    Rankings are always created separately for each organisation type.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data.
    metricid_column : str
        Column name for metric IDs.
    values_col :str
        Column name for values to be scored.
    metricids : list
        List of the metric IDs to score using this method.
    thresholds : dict
        Dictionary where keys are metric IDs and values are tuples
        (threshold, comparison_type). Comparison_type is either '>=' or '>'.
    orgtype_column : str
        Column name for organisation type.  Default is "Trust_type".

    Returns
    -------
    df_filtered : pd.DataFrame
        Dataframe where the newly created scores are presented in the value column and
        the metricID is updated to start with OF1.
    """

    # Filter dataframe to just target metrics and create a copy
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Initialize the Score column with zeros
    df_filtered["Score"] = 0.0

    # Iterate over each metric ID and its corresponding threshold and comparison type
    for metric_id, (threshold, comparison) in thresholds.items():
        # Get the values for the current metric ID

        # Loop through for each org type for each metric
        all_org_types = (df_filtered[df_filtered[metricid_column] == metric_id]
                         [orgtype_column].unique())
        for org_type in all_org_types:
            values = df_filtered.loc[(df_filtered[metricid_column] == metric_id) &
                                     (df_filtered[orgtype_column] == org_type),
                                     values_col].values

            # Apply the ranking based on the comparison and threshold
            if threshold < 0:
                ranks_col = pd.Series(values).rank(method="min", ascending=True)
            else:
                if comparison == ">":
                    ranks_col = pd.Series(values).rank(method="min", ascending=False)
                elif comparison == ">=":
                    ranks_col = pd.Series(values).rank(method="min", ascending=False)
                elif comparison == "<":
                    ranks_col = pd.Series(values).rank(method="min", ascending=True)
                elif comparison == "<=":
                    ranks_col = pd.Series(values).rank(method="min", ascending=True)

            # Add rank back on inside the loop so it appends for each org type
            df_filtered.loc[(df_filtered[metricid_column] == metric_id)
                            & (df_filtered[orgtype_column] == org_type),
                            "Rank"] = ranks_col.to_numpy().astype(int)

        # Come out of the loop and re-assign values to use for scoring
        values = df_filtered.loc[df[metricid_column] == metric_id, values_col].values

        # Initialize scores array with zeros
        scores = np.zeros_like(values, dtype=float)

        # Apply the appropriate comparison to assign a score of 4
        # Also set method for percentile ranks.  This is "max" if we later take the
        # negative of the ranks when scaling and "min" otherwise.  The method for the
        # ranks column is always "min".

        if threshold < 0:  # Reverse logic for negative thresholds
            if comparison == ">":
                score_1_indices = np.where(values < threshold)[0]
                remaining_indices = np.where(values >= threshold)[0]
                percentile_rank_method = "min"
            elif comparison == ">=":
                score_1_indices = np.where(values <= threshold)[0]
                remaining_indices = np.where(values > threshold)[0]
                percentile_rank_method = "min"
        else:  # Standard logic where threshold is positive
            if comparison == ">":
                score_1_indices = np.where(values > threshold)[0]
                remaining_indices = np.where(values <= threshold)[0]
                percentile_rank_method = "max"
            elif comparison == ">=":
                score_1_indices = np.where(values >= threshold)[0]
                remaining_indices = np.where(values < threshold)[0]
                percentile_rank_method = "max"
            elif comparison == "<":
                score_1_indices = np.where(values < threshold)[0]
                remaining_indices = np.where(values >= threshold)[0]
                percentile_rank_method = "min"
            elif comparison == "<=":
                score_1_indices = np.where(values <= threshold)[0]
                remaining_indices = np.where(values > threshold)[0]
                percentile_rank_method = "min"

        # Assign scores of 1
        scores[score_1_indices] = 1

        # Get the remaining values
        remaining_values = values[remaining_indices]

        # Use pandas to rank values with ties getting the same average rank
        if len(remaining_values) > 0:
            remaining_series = pd.Series(remaining_values)
            ranks = remaining_series.rank(method=percentile_rank_method)
            max_rank = np.max(ranks)

            # Normalize ranks between 0 and 1
            percentile_ranks = (ranks - 1) / (max_rank - 1)

            # Use the threshold to determine whether remainder scores are
            # ranked 2-4 or 4-2
            if threshold >= 0 and comparison in (">", ">="):
                scaled_scores = 4 - (percentile_ranks * (4 - 2))
            else:
                # Default to low = 2, high = 4
                scaled_scores = 2 + (percentile_ranks * (4 - 2))

            # Assign the scaled scores to the appropriate indices
            scores[remaining_indices] = scaled_scores

        # Update the DataFrame with the scores
        df_filtered.loc[df_filtered[metricid_column] == metric_id, "Score"] = scores

    # Update metricID to replace 3rd character with 1 to identify the metric as a
    # ranking score
    df_filtered["metricID"] = (df_filtered["metricID"].str.replace(r"^OF0", "OF1",
                                                                   regex=True))

    # Update value with Score and then drop the Score field as this won't be
    # needed to later append to main dataframe
    df_filtered["value"] = df_filtered["Score"]
    df_filtered = df_filtered.drop(columns=["Score"])

    return df_filtered


def calculate_floor_and_tertile_scores(df, metricid_column, values_col,
                                       metricids, thresholds,
                                       orgtype_column="Trust_type"):
    """
    This function applied the target and even tertiles methodology.
    Where a defined threshold is not met the org receives a score of 4.
    All remaining values are scored by even tertiles based on how
    far from the threshold they are (furthest from target received a score of
    1).

    Rankings are created separately for each organisation type.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data.
    metricid_column : str
        Column name for metric IDs.
    values_col : str
        Column name for values to be scored.
    metricids :list
        List of the metric IDs to score using this method.
    thresholds : dict
        Dictionary where keys are metric IDs and values are tuples
        (threshold, comparison_type). Comparison_type is either '>=' or '>'.
    orgtype_column : str
        Column name for organisation type.  Default is "Trust_type".

    Returns
    -------
    df_filtered : pd.DataFrame
        Dataframe where the newly created scores are presented in the value column and
        the metricID is updated to start with OF1.
    """

    # Filter dataframe to just floor metrics and create a copy
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Initialize the Score column with zeros
    df_filtered["Score"] = 0.0

    # Iterate over each metric ID and its corresponding threshold and comparison type
    for metric_id, (threshold, comparison) in thresholds.items():

        # Loop for each of the org types to apply ranking per org type
        all_org_types = (df_filtered[df_filtered[metricid_column] == metric_id]
                         [orgtype_column].unique())
        for org_type in all_org_types:
            values = df_filtered.loc[(df_filtered[metricid_column] == metric_id) &
                                     (df_filtered[orgtype_column] == org_type),
                                     values_col].values
            ranks_col = pd.Series(values).rank(method="min", ascending=False)

            # Add the ranks back onto the dataframe inside the loop
            df_filtered.loc[(df_filtered[metricid_column] == metric_id)
                            & (df_filtered[orgtype_column] == org_type),
                            "Rank"] = ranks_col.to_numpy().astype(int)

        # Get the values for the current metric ID to use in scoring
        values = df_filtered.loc[df[metricid_column] == metric_id, values_col].values

        # Initialize scores array with zeros
        scores = np.zeros_like(values, dtype=float)

        # Apply the appropriate comparison to assign a score of 1
        # Also set method for percentile ranks.  This is "max" if we later take the
        # negative of the ranks when scaling and "min" otherwise.
        if comparison == "<":
            score_4_indices = np.where(values < threshold)[0]
            remaining_indices = np.where(values >= threshold)[0]
            percentile_rank_method = "max"
        elif comparison == "<=":
            score_4_indices = np.where(values <= threshold)[0]
            remaining_indices = np.where(values > threshold)[0]
            percentile_rank_method = "max"

        # Assign scores of 4
        scores[score_4_indices] = 4

        # Get the remaining values
        remaining_values = values[remaining_indices]

        # Use pandas to rank values with ties getting the same average rank
        if len(remaining_values) > 0:
            remaining_series = pd.Series(remaining_values)
            ranks = remaining_series.rank(method=percentile_rank_method)
            max_rank = np.max(ranks)
            percentile_ranks = (ranks - 1) / (max_rank - 1)

            # Scale the percentile ranks to scores between 1 and 3
            scaled_scores = 1 + 2 * (1 - percentile_ranks)

            # Assign the scaled scores to the appropriate indices
            scores[remaining_indices] = scaled_scores

        # Update the DataFrame with the scores
        df_filtered.loc[df_filtered[metricid_column] == metric_id, "Score"] = scores

    # Update metricID to replace 3rd character with 1 so that we can later identify
    # the metric as a ranking score metric
    df_filtered["metricID"] = (df_filtered["metricID"].str.replace(r"^OF0", "OF1",
                                                                   regex=True))

    # Update value with Score and then drop the Score field as this won't be
    # needed to later append to main dataframe
    df_filtered["value"] = df_filtered["Score"]
    df_filtered = df_filtered.drop(columns=["Score"])

    return df_filtered


def calculate_override_hcai_score(df):
    """
    This function is used to calculate healthcare associated infections (HCAI) metric
    scores where the input value contains a combination of threshold rates and number of
    infections.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data.

    Returns
    -------
    df_combined : pd.DataFrame
        Dataframe with the HCAI override scores applied.

    """
    # Create an empty list to append the dfs with the scores to
    hcai_scores = []

    # Loop through metrics with overrides
    for metric in param.TRUST_HCAI_METRIC_OVERRIDE:

        # Filter dataframe to metric being scored
        df_filtered = df[df["metricID"] == metric].copy()

        # Select affected trusts
        trusts_to_override = param.TRUSTS_TO_OVERRIDE.get(metric)
        df_override = (df_filtered[df_filtered["providerCode"].isin
                                   (trusts_to_override)].copy())

        # Create dataframe of all other trusts
        df_remaining = (df_filtered[~df_filtered["providerCode"].isin
                                    (trusts_to_override)].copy())

        # Update metricID to start with OF1 for affected trusts
        df_override["metricID"] = (df_override["metricID"].str.replace
                                   (r'^OF0', 'OF1', regex=True))

        # Apply logic based on number of infections
        df_override.loc[(df_override["value"] == 0), "Score"] = 1
        df_override.loc[(df_override["value"] == 1), "Score"] = 2
        df_override.loc[(df_override["value"] == 2), "Score"] = 3
        df_override.loc[(df_override["value"] >= 3), "Score"] = 4

        # Update value column with new score and then drop Score column
        df_override["value"] = df_override["Score"]
        df_override = df_override.drop(columns=["Score"])

        # Score remaining trusts with standard target and tertile methodology
        df_remaining = calculate_target_and_tertile_scores(df_remaining, "metricID",
                                                           "value",
                                                           [metric],
                                                           param.TRUST_HCAI_THRESHOLD)

        # Drop Rank column as need to recalculate when override trusts are added
        df_remaining = df_remaining.drop(columns=["Rank"])

        # Append two trust files to a single file
        df_final = pd.concat([df_remaining, df_override], ignore_index=True)

        # Get a list of all the types
        all_org_types = list(df_final["Trust_type"].unique())

        # Add an empty list to append the ranking dfs to
        ranks = []

        # For each trust type calculate the ranks
        for trust_type in all_org_types:
            df_ranks = df_final.copy()
            df_ranks = df_ranks.loc[df_ranks["Trust_type"] == trust_type]
            df_ranks["Rank"] = df_ranks["value"].rank(method="min").astype(int)
            ranks.append(df_ranks)

        # Creating the final rank df
        df_rank_final = pd.concat(ranks)

        # Merge on rank
        df_final = pd.merge(df_final, df_rank_final[["providerCode", "Rank"]],
                            on="providerCode", how="left")

        # Add df to list
        hcai_scores.append(df_final)

    # Create the combined data frame with the scores for each metric
    df_combined = pd.concat(hcai_scores)

    return df_combined

# These functions create any final summary metrics from data scored using above
# scored dataframes


def create_combined_hcai_score(df, method="average", weighting=0.33):
    """
    This function creates the combined healthcare associated infections
    (HCAI) score.  The function filters to the three individual scored infection
    metrics (OF1020 for MRSA, OF1048 for E.coli and OF1088 for C.diff) and creates
    a combined metric score (OF5006) by taking the average of these metric scores.
    Alternatively, a weighting can be applied to each metric score.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data.
    method : str
        Defines how the combined HCAI score is calculated using a weighting
             or an average. The default is "average".
    weighting: float
        Value defining the weighting to apply to each metric when
        using the weighting method. The default is 0.33.

    Returns
    -------
    df_order: pd.DataFrame
        Dataframe with new OF5506 combined metric score appended.

    """
    # Define parameters needed in function
    metricid_column = "metricID"
    metricids = ["OF1020", "OF1048", "OF1088"]
    cols_to_keep = ["providerCode", "metricID", "value", "DomainName"]
    col_order = ["metricID", "providerCode", "value", "Description",
                 "DomainName", "SubDomainName"]
    new_metricID = "OF5006"
    new_metric_desc = "Healthcare acquired infections average score"
    new_metric_domain = "Patient safety"
    new_metric_sub_domain = "Patient safety"

    # Filter dataframe to metrics required and create a copy
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Keep just columns required for creating combined score
    df_filtered = df_filtered[cols_to_keep]

    # Pivot dataframe
    df_pivot = (df_filtered.pivot(index="providerCode", columns="metricID",
                                  values="value").reset_index())

    # Create new weighted score
    if method == "weighting":
        df_pivot["value"] = df_pivot[metricids].sum(axis=1) * weighting

    elif method == "average":
        df_pivot["value"] = df_pivot[metricids].mean(axis=1)

    else:
        raise ValueError("Method must be 'weighting' or 'average'")

    # Maintain just the providerCode and new combined value column
    df_pivot = df_pivot[["providerCode", "value"]].copy()

    # Add new metricID, description, domain and sub-domain columns
    df_pivot["metricID"] = new_metricID
    df_pivot["Description"] = new_metric_desc
    df_pivot["DomainName"] = new_metric_domain
    df_pivot["SubDomainName"] = new_metric_sub_domain

    # Apply column order
    df_order = df_pivot[col_order]

    return df_order


def create_combined_finance_score(df):
    """
    This function creates the combined finance score by applying a pre-defined
    logic based on the 2 finance metric scores OF1079 and OF1081.  The combined
    metric score is output as OF1080.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data.

    Returns
    -------
    df_order : pd.DataFrame
        Dataframe with new OF1080 combined metric score appended.

    """
    # Define parameters to filter data
    metricid_column = "metricID"
    metricids = ["OF1079", "OF1081"]
    cols_to_keep = ["providerCode", "metricID", "value", "DomainName"]
    col_order = ["metricID", "providerCode", "value", "Description",
                 "DomainName", "SubDomainName"]
    new_metricID = "OF1080"
    new_metric_desc = "Combined finance score"
    new_metric_domain = "Finance and productivity"
    new_metric_sub_domain = "Finance"

    # Filter dataframe to metrics required and create a copy
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Keep just columns required for creating combined score
    df_filtered = df_filtered[cols_to_keep]

    # Pivot dataframe
    df_pivot = (df_filtered.pivot(index="providerCode", columns="metricID",
                                  values="value").reset_index())

    # Define the scoring matrix to apply
    score_matrix = pd.DataFrame({1: [1, 1, 2, 3],
                                 2: [2, 2, 3, 4],
                                 3: [2, 3, 3, 4],
                                 4: [2, 3, 4, 4]
                                 }, index=[1, 2, 3, 4])

    # Apply the scoring matrix to the dataframe and create new combined score
    df_pivot["value"] = ([score_matrix.loc[r, c] for r, c in zip
                          (df_pivot["OF1081"], df_pivot["OF1079"])])

    # Drop the original metricids as these are no longer needed
    df_pivot = df_pivot.drop(columns=metricids)

    # Maintain just the providerCode and new combined value column
    df_pivot = df_pivot[["providerCode", "value"]].copy()

    # Add new metricID, description, domain and sub-domain columns
    df_pivot["metricID"] = new_metricID
    df_pivot["Description"] = new_metric_desc
    df_pivot["DomainName"] = new_metric_domain
    df_pivot["SubDomainName"] = new_metric_sub_domain

    # Apply column order
    df_order = df_pivot[col_order]

    return df_order


def create_average_metric_score(df):
    """
    This function creates the average metric score from derived OF1 metric scores and the
    OF5006 combined HCAI score.
    The function filters any OF1 metric scores that are not included in the
    calculation of the average metric score, and then calculates the mean value
    across all remaining OF1 metrics.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data - this must include all OF1 derived values.

    Returns
    -------
    df_order : pd.DataFrame
        Dataframe with new OF5002 average metric score appended.

    """

    # Define parameters needed in function
    metricid_column = "metricID"
    metricids_to_remove = ["OF1020", "OF1048", "OF1088", "OF1079", "OF1081"]
    cols_to_keep = ["providerCode", "metricID", "value", "DomainName"]
    col_order = ["metricID", "providerCode", "value", "Description",
                 "DomainName", "SubDomainName"]
    new_metricID = "OF5002"
    new_metric_desc = "Average metric score"
    new_metric_domain = "Summary"
    new_metric_sub_domain = "Summary"

    # Select all scores (OF1 metrics or OF5006 combined HCAI metric)
    df_scores = df.loc[(
        (df["metricID"].str.slice(2, 3) == "1") | (df["metricID"] == "OF5006"))]

    # Remove any metrics not used in the calculation of average metric score
    df_filtered = (df_scores[~df_scores[metricid_column].isin
                             (metricids_to_remove)].copy())

    # Keep just columns required for creating combined score
    df_filtered = df_filtered[cols_to_keep]

    # Create a list of metricids to calculate average from
    metricids = df_filtered["metricID"].dropna().unique().tolist()

    # Pivot dataframe
    df_pivot = (df_filtered.pivot(index="providerCode", columns="metricID",
                                  values="value").reset_index())

    # Calculate average across columns
    df_pivot["value"] = df_pivot[metricids].mean(axis=1)

    # Maintain just the providerCode and new combined value column
    df_pivot = df_pivot[["providerCode", "value"]].copy()

    # Add new metricID, description, domain and sub-domain columns
    df_pivot["metricID"] = new_metricID
    df_pivot["Description"] = new_metric_desc
    df_pivot["DomainName"] = new_metric_domain
    df_pivot["SubDomainName"] = new_metric_sub_domain

    # Apply column order
    df_order = df_pivot[col_order]

    return df_order


def create_overall_segment_score_preadjustment(df):
    """
    This function creates the pre-adjusted segment score from the average
    metric value.
    The average metric score is rounded to 2dp prior to this calculation.
    The function calculates the lower quartile, median and upper quartile values
    for the overall dataset, and then compares the individual average metric
    values for each trust and assigns a 1-4 segment based on a comparison to
    the quartile values.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data - this must include the average metric
        score OF5002.

    Returns
    -------
    df_order : pd.DataFrame
        Dataframe with new OF5003 unadjusted segment appended.

    """

    # Define parameters needed in function
    metricid_column = "metricID"
    metricids = ["OF5002"]
    cols_to_keep = ["providerCode", "metricID", "value", "DomainName"]
    col_order = ["metricID", "providerCode", "value", "Description",
                 "DomainName", "SubDomainName"]
    new_metricID = "OF5003"
    new_metric_desc = "Unadjusted segment"
    new_metric_domain = "Summary"
    new_metric_sub_domain = "Summary"

    # Select derived average metric score rows
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Round average metric score to 2dp prior to calculating quartiles
    df_filtered["value"] = helpers.round_half_up(df_filtered["value"], 2)

    # Calculate the lower quartile, median and upper quartile values for the
    # dataframe
    percentile_values = np.percentile(df_filtered["value"], [25, 50, 75])

    # Define the score each quartile will receive
    scores = [1, 2, 3, 4]

    # Define the conditions for how to assign values to scores
    conditions = [
        df_filtered["value"] <= percentile_values[0],
        df_filtered["value"].between(percentile_values[0],
                                     percentile_values[1], inclusive="right"),
        df_filtered["value"].between(percentile_values[1],
                                     percentile_values[2], inclusive="right"),
        df_filtered["value"] > percentile_values[2]]

    # Apply the conditions to create a new quartile rank column
    df_filtered["quartile_rank"] = np.select(conditions, scores)

    # Update value column with values from quartile rank column
    df_filtered["value"] = df_filtered["quartile_rank"]

    # Keep just columns required for later append
    df_filtered = df_filtered[cols_to_keep]

    # Add new metricID, description, domain and sub-domain columns
    df_filtered["metricID"] = new_metricID
    df_filtered["Description"] = new_metric_desc
    df_filtered["DomainName"] = new_metric_domain
    df_filtered["SubDomainName"] = new_metric_sub_domain

    # Apply column order
    df_order = df_filtered[col_order]

    return df_order


def create_final_overall_segment_score(df):
    """
    This function creates the final segment from the pre-adjusted segment and the
    finance override.
    If a trust is in financial deficit then it is downgraded to segment 3 if its
    pre-adjusted segment is 1 or 2.

    Parameters
    ----------
    df : pd.DataFrame
        Dataframe containing the data - this must include the Unadjusted segment
        (OF5003) and the Financial override flag (OF5004).

    Returns
    -------
    df_order : Dataframe with new OF5000 final segment appended

    """

    metricid_column = "metricID"
    metricids = ["OF5003", "OF5004"]
    cols_to_keep = ["providerCode", "metricID", "value", "DomainName"]
    col_order = ["metricID", "providerCode", "value", "Description",
                 "DomainName", "SubDomainName"]
    new_metricID = "OF5000"
    new_metric_desc = "Adjusted segment"
    new_metric_domain = "Summary"
    new_metric_sub_domain = "Summary"

    # Filter data to required metrics (average metric score and financial deficit
    # flag)
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Filter to just columns required
    df_filtered = df_filtered[cols_to_keep]

    # Pivot dataframe so metrics become columns
    df_pivot = (df_filtered.pivot(index="providerCode", columns="metricID",
                                  values="value").reset_index())

    # Create the value field
    df_pivot["value"] = df_pivot["OF5003"]
    # Downweight segments 1 and 2 to 3 if the trust is in financial deficit
    df_pivot.loc[df_pivot["OF5003"].isin([1, 2]) & (df_pivot["OF5004"] == 1),
                 "value"] = 3

    # Maintain just the providerCode and new combined value column
    df_pivot = df_pivot[["providerCode", "value"]].copy()

    # Add new metricID, description, domain and sub-domain columns
    df_pivot["metricID"] = new_metricID
    df_pivot["Description"] = new_metric_desc
    df_pivot["DomainName"] = new_metric_domain
    df_pivot["SubDomainName"] = new_metric_sub_domain

    # Apply column order
    df_order = df_pivot[col_order]

    return df_order


def create_domain_summary_scores(df):
    """
    Creates the average domain score for all metricIDs within
    the domain (the domain to metricID mappings are
    detailed in TRUST_METRIC_LIST in parameters.py).

    Parameters
    ----------
    df : pandas.DataFrame
       Dataframe containing the python scored individual metric scores (starting OF1).

    Returns
    -------
    df_order : pandas.DataFrame
       Dataframe containing the domain average metric scores (starting OF40).

    """

    # Select all scores (OF1 metrics or OF5006 combined HCAI metric)
    df_scores = df.loc[(
        (df["metricID"].str.slice(2, 3) == "1") | (df["metricID"] == "OF5006"))]

    # Remove the individual HCAI metric scores and finance metric scores
    metricid_column = "metricID"
    metricids_to_remove = ["OF1020", "OF1048", "OF1088", "OF1079", "OF1081"]

    # Remove any metrics not used in the calculation of average metric score
    df_filtered = (df_scores[~df_scores[metricid_column].isin
                             (metricids_to_remove)].copy())

    # Group by domain and trust code, then get the mean
    # score
    df_sum = (df_filtered.groupby(by=["DomainName", "providerCode"])
              .agg(value=("value", "mean"))).reset_index()

    # List to store the domain name
    new_vals = []

    # Loop through the domains and add "domain score" to get the name
    for x in df_sum["DomainName"].tolist():
        new_val = f"{x} domain score"
        new_vals.append(new_val)

    # Set the other col values to be used
    mapping = {"Access to services domain score": "OF4000",
               "Finance and productivity domain score": "OF4003",
               "Effectiveness and experience domain score": "OF4005",
               "Patient safety domain score": "OF4002",
               "People and workforce domain score": "OF4004"}
    df_sum["Description"] = new_vals
    df_sum["metricID"] = df_sum["Description"].map(mapping)
    df_sum["SubDomainName"] = new_vals

    # Apply column order
    col_order = ["providerCode", "metricID", "Description", "value",
                 "DomainName", "SubDomainName"]
    df_order = df_sum[col_order]

    return df_order


def create_domain_quartiles(df):
    """
    Creates the quartiles for each domain using the domain average metric scores.

    Parameters
    ----------
    df : pandas.DataFrame
       Dataframe containing the domain average metric scores.

    Returns
    -------
    df_combined : pandas.DataFrame
       Dataframe containing the domain quartiles for each domain
       (starting OF41).

    """
    # Define parameters needed in function
    metricid_column = "metricID"
    metricids = ["OF4000", "OF4002", "OF4003", "OF4004", "OF4005"]
    cols_to_keep = ["providerCode", "metricID", "value", "DomainName"]
    col_order = ["providerCode", "metricID", "Description", "value",
                 "DomainName", "SubDomainName"]

    # Set the mapping to metric ids for domain quartiles
    mapping = {"Access to services domain segment": "OF4100",
               "Finance and productivity domain segment": "OF4103",
               "Effectiveness and experience domain segment": "OF4105",
               "Patient safety domain segment": "OF4102",
               "People and workforce domain segment": "OF4104"}

    # Create an empty list to append the dfs with the quartiles to
    domain_quartiles = []

    # Loop through each domain
    for metric in metricids:
        df_filtered = df[df[metricid_column] == metric].copy()

        # Round average metric score to 2dp prior to calculating quartiles
        df_filtered["value"] = helpers.round_half_up(df_filtered["value"], 2)

        # Calculate the lower quartile, median and upper quartile values for the
        # dataframe
        percentile_values = np.percentile(df_filtered["value"], [25, 50, 75])

        # Define the score each quartile will receive
        scores = [1, 2, 3, 4]

        # Define the conditions for how to assign values to scores
        conditions = [
            df_filtered["value"] <= percentile_values[0],
            df_filtered["value"].between(percentile_values[0],
                                         percentile_values[1], inclusive="right"),
            df_filtered["value"].between(percentile_values[1],
                                         percentile_values[2], inclusive="right"),
            df_filtered["value"] > percentile_values[2]]

        # Apply the conditions to create a new quartile rank column
        df_filtered["quartile_rank"] = np.select(conditions, scores)

        # Update value column with values from quartile rank column
        df_filtered["value"] = df_filtered["quartile_rank"]

        # Keep just columns required for later append
        df_filtered = df_filtered[cols_to_keep]

        # Add new description column, metricID and sub-domain
        df_filtered["Description"] = (df["DomainName"] + " domain segment")
        df_filtered["metricID"] = df_filtered["Description"].map(mapping)
        df_filtered["SubDomainName"] = (df["DomainName"] + " domain segment")

        # Apply column order
        df_order = df_filtered[col_order]

        # Add df to list
        domain_quartiles.append(df_order)

    # Create combined data frame with quartiles for all domains
    df_combined = pd.concat(domain_quartiles)

    return df_combined


def rank_overall_segment_score(df):
    """
    Creates final ranking for the trust. The final rank is generated by sorting first on
    overall segment score (OF5000) and secondly on average metric score (OF5002).
    Trusts are assigned segment scores (integers) ranging from 1-4, the inclusion of the
    trust's average metric score gives greater granularity.

    Parameters
    ----------
    df : pandas.DataFrame
        Dataframe containing the metric and summary scores.

    Returns
    -------
    df_final: pandas.DataFrame
        Dataframe with new Rank column applied for OF5000.

    """
    # Create dataframe to update with rank
    df_final = df.copy()

    # Create a dataframe just containing OF5000 and OF5002 for ranking later
    df_overall_segment = (df[df["metricID"].isin(["OF5000", "OF5002"])]).copy()

    # Create a temporary value_for_ranking column so that average metric value (OF7002)
    # can be rounded to 2 dp
    col = "value"
    metric_col = "metricID"
    df_overall_segment.loc[:, "temp_value_for_ranking"] = df_overall_segment[col]

    # Apply rounding only to metricID 'OF5002'
    mask = df_overall_segment[metric_col] == "OF5002"
    df_overall_segment.loc[mask, "temp_value_for_ranking"] = (df_overall_segment.loc
                                                              [mask, col].apply
                                                              (lambda x: helpers.
                                                               round_half_up(x, 2)))

    # Undertake ranking for OF5000 - pivot data so values for each metric ID are in
    # columns
    df_rank_piv = pd.pivot_table(df_overall_segment, values="temp_value_for_ranking",
                                 index=["providerCode", "Trust_type"],
                                 columns="metricID").reset_index()

    # Get a unique list of trust types
    trust_types = list(df_rank_piv["Trust_type"].unique())
    # Set an empty dfs for the individual ranking dfs to be appended to
    dfs = []
    # Loop through the trust types and calculate rank for each one - appending the final
    # df to the list
    for trust_type in trust_types:
        df = df_rank_piv.copy()
        df = df.loc[df["Trust_type"] == trust_type]
        df["Rank"] = (df[["OF5000", "OF5002"]].apply(tuple, axis=1).
                      rank(method="min", ascending=True))
        dfs.append(df)

    df_rank_final = pd.concat(dfs)

    # Drop columns no longer required
    df_rank_final = df_rank_final.drop(columns=["OF5000", "OF5002"])

    # Update rank column for OF5000 in original dataframe
    condition = df_final["metricID"] == "OF5000"
    rk_map = df_rank_final.set_index("providerCode")["Rank"]
    df_final.loc[condition, "Rank"] = df_final.loc[condition, "providerCode"].map(rk_map)

    return df_final


def create_rsp_override_final_segment_metric(df):
    """
    Creates and appends a new metric to the end of an input dataframe - OF5005
    which updates OF5000 to override the segment with 5 if the organisation is in RSP.

    Parameters
    ----------
    df : pandas.DataFrame
        Dataframe containing all metricIDs.  This must include the adjusted segment score
        (OF5000) and the RSP flag (OF5007)

    Returns
    -------
    df_final: pandas.DataFrame
        Dataframe with new OF5005 metric appended.


    """

    metricid_column = "metricID"
    metricids = ["OF5000", "OF5007"]
    cols_to_keep = ["providerCode", "metricID", "value", "DomainName"]
    col_order = ["metricID", "providerCode", "value", "Description",
                 "DomainName", "SubDomainName"]
    new_metricID = "OF5005"
    new_metric_desc = "Final segment score override"
    new_metric_domain = "Summary"
    new_metric_sub_domain_name = "Summary"

    # Filter data to required metrics (average metric score and financial deficit
    # flag)
    df_filtered = df[df[metricid_column].isin(metricids)].copy()

    # Filter to just columns required
    df_filtered = df_filtered[cols_to_keep]

    # Pivot dataframe so metrics become columns
    df_pivot = (df_filtered.pivot(index="providerCode", columns="metricID",
                                  values="value").reset_index())

    # Create new value column and populate with overall segment score
    df_pivot["value"] = df_pivot["OF5000"]

    # Override value with 5 where OF5007 flag is 1
    df_pivot.loc[df_pivot["OF5007"] == 1, "value"] = 5

    # Maintain just the providerCode and new combined value column
    df_pivot = df_pivot[["providerCode", "value"]].copy()

    # Add new metricID, description, domain and sub-domain columns
    df_pivot["metricID"] = new_metricID
    df_pivot["Description"] = new_metric_desc
    df_pivot["DomainName"] = new_metric_domain
    df_pivot["SubDomainName"] = new_metric_sub_domain_name

    # Apply column order
    df_order = df_pivot[col_order]

    return df_order


def rank_domain_and_finalsegment_metrics(df):
    """
    Creates ranking for domain (OF4) and final segment scores (OF5) where appropriate
    for ranking.

    Parameters
    ----------
    df : pandas.DataFrame
        Dataframe containing domain and final segment scores.

    Returns
    -------
    df_final: pandas.DataFrame
        Dataframe with new Rank column applied for OF4 and OF5 metrics.

    """
    # Create dataframe to update with rank
    df_final = df.copy()

    # Create dataframe of OF4 and OF5 metrics
    df_rest = df[df["metricID"].str.startswith(("OF4", "OF5"))]

    # Exclude Oversight framework segment (OF5000) as ranking will need to
    # incorporate the OF5000 score and average metric value
    df_rest = (df_rest[~(df_rest["metricID"] == "OF5000")]).copy()

    # Create a temporary value_for_ranking column containing average metric score or
    # domain score rounded to 2dp
    col = "value"
    df_rest.loc[:, "temp_value_for_ranking"] = df_rest[col]
    df_rest["temp_value_for_ranking"] = (helpers.round_half_up(
        df_rest["temp_value_for_ranking"], 2))

    # Create all combinations of metricID and trust type for ranking of scores
    combinations = df_rest[['metricID', 'Trust_type']].drop_duplicates()

    # Define excluded metrics when ranking
    metrics_to_exclude = param.SCORES_NOT_TO_RANK

    # Create container for all rows (ranked and unranked)
    final_frames = []

    # Loop through each combination of metricID and trust type and
    # create rank
    for _, row in combinations.iterrows():
        metric_id = row['metricID']
        trust_type = row['Trust_type']

        df_subset = df_rest[
            (df_rest['metricID'] == metric_id) &
            (df_rest['Trust_type'] == trust_type)
        ].copy()

        if df_subset.empty:
            continue

        if metric_id not in metrics_to_exclude:
            df_subset["Rank"] = df_subset["temp_value_for_ranking"].rank(method="min")
        else:
            df_subset["Rank"] = np.nan

        final_frames.append(df_subset)

    # Combine all rows
    df_rest = pd.concat(final_frames, ignore_index=True)

    # Filter to necessary columns
    cols_to_keep = ["metricID", "providerCode", "Rank"]
    df_rest = df_rest[cols_to_keep]

    # Left-merge to bring new ranks into original data
    df_final = df_final.merge(
        df_rest.rename(columns={"Rank": "Rank_new"}),
        on=["metricID", "providerCode"],
        how="left"
        )

    # Overwrite Rank only when Rank_new is present
    mask = df_final["Rank_new"].notna()
    df_final.loc[mask, "Rank"] = df_final.loc[mask, "Rank_new"]

    # Drop the Rank_new column
    df_final.drop(columns=["Rank_new"], inplace=True)

    return df_final


def append_value_ranks_to_df(df):
    """
    Creates a new dataframe where rank from OF1 metrics is used to populate the rank
    field for the OF0 value metrics.

    Parameters
    ----------
    df : pandas.DataFrame
        Dataframe with ranks for OF1 metrics.

    Returns
    -------
    df_final : pandas.DataFrame
        Dataframe in which a Rank column is appended populated for the OF0 metric values.

    """
    # Create dataframe to update with rank
    df_final = df.copy()

    # Extract ranks from OF1 metrics for matching to OF0 metrics
    df_value_ranks = (df[df["metricID"]
                      .str.startswith("OF1")][["providerCode", "metricID", "Rank"]])

    # Replace OF1 with OF0 in metric ID
    df_value_ranks["metricID"] = df_value_ranks["metricID"].str.replace("OF1", "OF0",
                                                                        regex=True)

    # Filter to necessary columns
    cols_to_keep = ["metricID", "providerCode", "Rank"]
    df_value_ranks = df_value_ranks[cols_to_keep]

    # Left-merge to bring new ranks into original data
    df_final = df_final.merge(
        df_value_ranks.rename(columns={"Rank": "Rank_new"}),
        on=["metricID", "providerCode"],
        how="left"
        )

    # Overwrite Rank only when Rank_new is present
    mask = df_final["Rank_new"].notna()
    df_final.loc[mask, "Rank"] = df_final.loc[mask, "Rank_new"]

    # Drop the Rank_new column
    df_final.drop(columns=["Rank_new"], inplace=True)

    return df_final
