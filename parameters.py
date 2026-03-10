import pathlib

QUARTER = "Q2_2025_26"

BASE_DIR = pathlib.Path(r"\\projectfilepath")
INPUT_DIR = BASE_DIR / "Data"
OUTPUT_DIR = BASE_DIR / "Outputs"

# Input data
TRUST_DATA = INPUT_DIR / "Trust_data.csv"

# Trust type reference data
TRUST_TYPE = INPUT_DIR / "Trust_type.csv"
# Metric dates reference data
METRIC_DATES = INPUT_DIR / "Metric_dates.csv"
# Metric units reference data
METRIC_UNITS = INPUT_DIR / "Metric_units.csv"

# Rename columns on import
INPUT_COLS_RENAME = {"Code": "providerCode",
                     "InternalID": "metricID",
                     "Value": "value"}

# Trusts that we shouldn't see in the data due to mergers
MERGED_TRUSTS = ["RAP", "RY9", "R1C", "RRP", "TAF", "RYK"]

# --- Expected metrics, columns and data types required for import and pre-processing ---

# Any metrics that need to be dropped
NON_SCORING_METRICS_TO_DROP = ["OF0008", "OF0033", "OF0040", "OF0070", "OF1045",
                               "OF0027", "OF0031", "OF0068", "OF1068"]

SCORES_NOT_TO_RANK = ["OF1035", "OF1046", "OF1067", "OF1069", "OF4100", "OF4102",
                      "OF4103", "OF4104", "OF4105", "OF5000", "OF5003", "OF5004",
                      "OF5005", "OF5006", "OF5007"]

METRICS_NOT_TO_RANK = ["OF0020", "OF0048", "OF0088", "OF1020", "OF1048", "OF1088"]


# The metric list for trust and what domain each metric belongs in
TRUST_METRIC_LIST = {"Access to services": ["OF0023", "OF0003", "OF0106", "OF0005",
                                            "OF0010", "OF0011", "OF0013", "OF0014",
                                            "OF0017", "OF0041", "OF1023", "OF1003",
                                            "OF1106", "OF1005", "OF1010", "OF1011",
                                            "OF1013", "OF1014", "OF1017", "OF1041",
                                            "OF4000", "OF4100"],
                     "Effectiveness and experience": ["OF0063", "OF0069", "OF0035",
                                                      "OF0047", "OF0025", "OF0046",
                                                      "OF0057", "OF0028", "OF1063",
                                                      "OF1069", "OF1035", "OF1047",
                                                      "OF1025", "OF1046", "OF1057",
                                                      "OF1028", "OF4005", "OF4105"],
                     "Finance and productivity": ["OF0079", "OF0081", "OF0085", "OF0086",
                                                  "OF1079", "OF1080", "OF1081", "OF1085",
                                                  "OF1086", "OF4003", "OF4103"],
                     "Patient safety": ["OF0061", "OF0067", "OF0088", "OF0020", "OF0048",
                                        "OF0016", "OF1061", "OF1067", "OF1088", "OF1020",
                                        "OF1048", "OF1016", "OF4002", "OF4102"],
                     "People and workforce": ["OF0084", "OF0082", "OF1084", "OF1082",
                                              "OF4004", "OF4104"],
                     "Summary": ["OF5000", "OF5002", "OF5003", "OF5004", "OF5006",
                                 "OF5007"]}

# The sub-domain list
TRUST_DOMAIN_LIST = {"Elective care": ["OF0023", "OF0003", "OF0106", "OF0005",
                                       "OF1023", "OF1003", "OF1106", "OF1005"],
                     "Cancer care": ["OF0010", "OF0011", "OF1010", "OF1011"],
                     "Urgent and emergency care": ["OF0013", "OF0014", "OF0017",
                                                   "OF1013", "OF1014", "OF1017"],
                     "Mental health care": ["OF0041", "OF1041"],
                     "Access to services domain score": ["OF4000"],
                     "Access to services domain segment": ["OF4100"],
                     "Patient experience": ["OF0069", "OF0035", "OF0047", "OF1069",
                                            "OF1035", "OF1047", "OF1046", "OF0046"],
                     "Patient safety domain score": ["OF4002"],
                     "Patient safety domain segment": ["OF4102"],
                     "Effective flow and discharge": ["OF0063", "OF1063", "OF0025",
                                                      "OF1025"],
                     "Effective out of hospital care": ["OF0057", "OF0028", "OF1057",
                                                        "OF1028"],
                     "Effectiveness and experience domain score": ["OF4005"],
                     "Effectiveness and experience domain segment": ["OF4105"],
                     "Finance": ["OF0079", "OF0081", "OF1079", "OF1080", "OF1081"],
                     "Productivity": ["OF0085", "OF0086", "OF1085", "OF1086"],
                     "Finance and productivity domain score": ["OF4003"],
                     "Finance and productivity domain segment": ["OF4103"],
                     "Patient safety": ["OF0061", "OF0067", "OF0088", "OF0020", "OF0048",
                                        "OF0016", "OF1061", "OF1067", "OF1088", "OF1020",
                                        "OF1048", "OF1016", "OF4002"],
                     "Retention and culture": ["OF0084", "OF0082", "OF1084", "OF1082"],
                     "People and workforce domain score": ["OF4004"],
                     "People and workforce domain segment": ["OF4104"],
                     "Summary": ["OF5000", "OF5002", "OF5003", "OF5004", "OF5006",
                                 "OF5007"]}

# The metrics that we receive that are already scored
PRE_SCORED_METRICS = ["OF1069", "OF1067", "OF1035", "OF1046"]

# --------------------- Details of the scoring metrics for trusts ---------------------

# The metrics to be scored using the even quartiles method where a lower value is better
TRUST_EVEN_QUART_LOWER = ["OF0063", "OF0082", "OF0005", "OF0086", "OF0025", "OF0028",
                          "OF0014"]

# The metrics to be scored using the even quartiles method where a higher value is better
TRUST_EVEN_QUART_HIGHER = ["OF0041", "OF0016", "OF0085", "OF0047", "OF0023", "OF0061",
                           "OF0084"]

# Metrics scored separately by trust type
TRUST_SCORE_BY_TYPE = ["OF0061", "OF0084"]

# Metrics that have bespoke scoring rules
TRUST_BESPOKE_METRICS = ["OF0079", "OF0081"]

# Metrics that are scored using the target and even tertiles method
TRUST_TARGET_TERTILE = ["OF0003", "OF0010", "OF0011",
                        "OF0017", "OF0013", "OF0106",
                        "OF0020"]

# The target for each of the metrics scored using target and even tertiles
TRUST_TARGET_TERTILE_THRESHOLD = {"OF0003": (1, "<"),
                                  "OF0010": (80, ">"),
                                  "OF0011": (75, ">"),
                                  "OF0017": (30, "<"),
                                  "OF0013": (78, ">="),
                                  "OF0106": (0, ">="),
                                  "OF0020": (0, "<=")}

# Metrics that are scored using the standard and even tertiles method
TRUST_THRESHOLD_NOT_MET_TERTILES = ["OF0057"]

# The standard for the metrics scored using standard and even tertiles method
TRUST_THRESHOLD_NOT_MET_TERTILES_THRESHOLD = {"OF0057": (70, "<")}

# Parameters required for HCAI scoring metric override (function
# 'calculate_override_hcai_score' in scoring_rules.py).  This is required
# as the value column for OF0088 and OF0048 contains a combination of threshold rates
# and number of infections. Additional metrics can be added below as needed.
TRUSTS_TO_OVERRIDE = {"OF0088": ["REP", "RP6", "RPC", "RQ3", "RRJ"],
                      "OF0048": ["RAN", "RP6", "RPC", "RRJ"]}

TRUST_HCAI_METRIC_OVERRIDE = ["OF0088", "OF0048"]

TRUST_HCAI_THRESHOLD = {"OF0088": (1, "<="),
                        "OF0048": (1, "<=")}

# Set the symbol to be used for not applicable (null) values in the outputs
NOT_APPLICABLE = "z"
