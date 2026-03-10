***Warning - this repository is a snapshot of a repository internal to NHS England. This means that links to some URLs may not work.***

Repository owner: Clinical Outcomes and Indicators team, NHS England

Email: england.nhs.oversightandassessment@nhs.net

To contact us raise an issue on GitHub or via email and we will respond promptly.

# Background

This repository contains the code used internally by NHS England to score
the NHS Oversight Framework metrics,  i.e. the individual metric scores and rank, 
the domain scores, segmentation and rank, 
and the overall trust scores, segmentation and rank. 
The data files produced by this code feed the public facing dashboard

As part of our commitment to transparency and improvement, NHS England has launched
a new interactive dashboard under the [NHS Oversight Framework 2025/26.](https://www.england.nhs.uk/nhs-oversight-framework/)

The dashboard provides a view of how NHS trusts are performing in key services
including urgent and emergency care, elective services, mental health and more.
For the first time, people can explore league tables that show how their local trust
compares with others across England in these individual services and at an overall level.

Based on their performance in these services along with other considerations,
such as overall level of financial deficit, each trust has been placed into one of four 
core segments. Segment 1 represents the organisations with the narrowest range of 
challenges while segment 4 contains those with the broadest.  Trusts in the lower 
performing segments are likely to receive additional support to help them improve but 
support can be provided to any organisation, where it is needed. For providers facing 
the most significant performance or governance challenges intensive, tailored support 
may be provided through the Recovery Support Programme accessed via segment 5.

The dashboard shows what segment each trust is in as well as the data that has been 
used to make this decision. More information on how segments are derived can be found
in the [NHS Oversight Framework methodology manual.](https://www.england.nhs.uk/long-read/nhs-oversight-framework-2025-26-methodology-manual/)

# Getting Started

## Clone repository
To clone repository, please see our [community of practice page](https://github.com/NHSDigital/rap-community-of-practice/blob/main/docs/training_resources/git/using-git-collaboratively.md).

## Set up environment
There is a requirements file to set up the python enviroment:
1. Pip using `requirements.txt`.

For details, please see our [virtual environments in the community of practice page](https://github.com/NHSDigital/rap-community-of-practice/blob/main/docs/training_resources/python/virtual-environments/venv.md).

Run the following command in Terminal or VScode to set up the packages:
```
pip install --user -r requirements.txt
```

# Directory structure:
```
nhs-oversight-framework-rap
│   create_publication.py                     - This script runs the entire publication
│   parameters.py                             - Parameters that define the how the publication will run
│   README.md
│   requirements.txt                          - Used to install the python dependencies
│   setup.py                                  - Used for Package and distribution management. Required when applying requirements.txt to virtual environments. 
│
├───src                                       - This is the main Python code directory for the project
│   │
│   ├───data_exports                          - Folder contains the modules used to export/write the project outputs
│   │     │   write_data.py                   - Functions for writing the data to external files
│   │
│   ├───data_ingestion                        - Folder contains the modules used to load/import source
│   │     │   load.py                         - Functions for reading in the required source data
│   │     │   pre-processing.py               - Functions for pre-processing the raw source data (also known as data preparation)
│   │
│   ├───processing                            - Folder contains the modules used to transform the source data into outputs
│   │     └───definitions                     - Folder contains the modules used to define the project outputs
│   │           │   scoring_rules.py          - Functions for scoring the NHS Oversight Framework metrics
│   │
│   └───utils                                 - This folder contains general functions that are used across the pipeline
│         │   helpers.py                      - Common general functions
│         │   logger_config.py                - Configuration functions for the project logger
│
└───tests
    └────unittests                            - Unit tests for Python functions          
            │   test_helpers.py    

 
```


# Runing the scoring process

There are two main files that users running the process will need to interact with:

- [parameters.py](paf-rap/parameters.py)

- [create_publication.py](paf-rap/create_publication.py)


The file parameters.py contains all of the things that we expect to change from one publication
to the next. Indeed, if the methodology has not changed, then this should be the only file you need
to modify. This file specifies the input and output folder locations, the specific metrics
that need scoring and the methodology for each one.

The publication process is run using the top-level script, create_publication.py. 
This script imports and runs all the required functions and from the sub-modules.

# Link to the publication dashboards
https://www.england.nhs.uk/nhs-oversight-framework/segmentation-and-league-tables/
This link also includes metadata and methodology documentation

# Authors and acknowledgment

Clinical Outcomes and Indicators Team, NHS England england.nhs.oversightandassessment@nhs.net