import pandas as pd
import numpy as np
import parameters as param
import src.data_exports.write_data as write
from src.data_ingestion import load, pre_processing
from src.processing.definitions import scoring_rules as scoring


def main():

    # ============================Trust processing=================================

    trust_file_path = param.TRUST_DATA
    org = "Trust"
    if org == "Trust":
        # Load the trust data
        df_trust = load.import_from_csv(trust_file_path,  None, None, None,
                                        ["ReportingDate"])

        # Load the trust type data
        df_trust_type = load.import_from_csv(param.TRUST_TYPE)

        # Apply any pre-processing steps
        df_trust_proc = (pre_processing.pre_process_data(df_trust, metric_list=param
                         .TRUST_METRIC_LIST))

        # Append trust type to df_trust_proc
        df_trust_proc = (pd.merge(df_trust_proc, df_trust_type.set_index("Org_code"),
                                  left_on="providerCode", right_index=True,
                                  how="left"))

        # Load metric dates
        df_metric_dates = load.import_from_csv(param.METRIC_DATES)

        # Load metric units
        df_metric_units = load.import_from_csv(param.METRIC_UNITS)

        # Calculate the median, lower quartile and upper quartile values
        # for each metric in df_trust_proc
        df_trust_stats = (pre_processing.calculate_median_and_quartiles
                          (df_trust_proc))

        # Apply individual metric scoring to data files
        df_trust_score = scoring.derive_metric_scores_trust(df_trust_proc,
                                                            df_trust_type)

        # Append summary statistics (median, lower and upper quartiles)
        # to  df_trust_score
        df_trust_score = pd.merge(df_trust_score, df_trust_stats,
                                  on=["metricID", "Trust_type"], how="left")

        # Apply overall metric segmentation to data files
        df_trust_all_scores = (scoring.derive_summary_scores_trust
                               (df_trust_score, df_trust_type))

        # Append metric units
        df_trust_all_scores = pre_processing.add_metric_units(df_trust_all_scores,
                                                              df_metric_units)

        # Update any empty metric units for OF1*** and OF5006 with 'score'
        df_trust_all_scores.loc[
            (
                (df_trust_all_scores["metricID"].str.startswith("OF1")) |
                (df_trust_all_scores["metricID"] == "OF5006")
            )
            & df_trust_all_scores["Units"].isna(),
            "Units"] = "score"

        # Append metric dates and replace reporting date with the metric date column
        df_trust_all_scores = pre_processing.add_reporting_dates(df_trust_all_scores,
                                                                 df_metric_dates)

        # Set any metric rankings to null where ranking is not required
        df_trust_all_scores.loc[df_trust_all_scores["metricID"].isin
                                (param.METRICS_NOT_TO_RANK), "Rank"] = np.nan

        # Sort dataframe by metricID and organisation code
        df_final = df_trust_all_scores.sort_values(by=["metricID", "providerCode"])

        # Update Units column to count for any trust with an HCAI override
        df_final.loc[df_final.apply(lambda row: row["providerCode"] in
                                    param.TRUSTS_TO_OVERRIDE.get(row['metricID'], []),
                                    axis=1), "Units"] = "count"

        # Output the dataframe containing the scores
        output_folder = param.OUTPUT_DIR
        write.write_csv(df_final, output_folder, "NHS_OF_Scored_Metrics_",
                        param.QUARTER)


main()
