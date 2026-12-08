# Data Directory

This directory contains datasets and data artefacts used by the RCIS
machine learning pipeline.

## Structure

- `raw/`: Original downloaded datasets. Do not modify source files.
- `annotations/`: Ground-truth labels and annotation mappings.
- `processed/`: Cleaned and transformed datasets.
- `sample/`: Small, approved samples for development and testing.

## Dataset Management

For every external dataset, document:

- Dataset name and source URL
- Authors and publication/reference
- Licence and usage conditions
- Geographic origin
- Collection method and sensor specifications
- Sampling frequency and measurement units
- Available labels and annotation format
- Files used by the project
- Any preprocessing or exclusions applied

## Data Provenance

Keep the following categories separate:

- `external_recorded`: Data obtained from an external dataset.
- `local_recorded`: Data genuinely collected in Mozambique.
- `synthetic`: Artificially generated or simulated data.

External dataset coordinates must retain their original geographic
location. Synthetic events must be explicitly identified as simulated.

Do not represent external or synthetic observations as actual
Maputo road-condition observations.

## Git Policy

Large raw and processed datasets are excluded from Git by default.
Commit documentation, annotation mappings and approved small samples.

Never commit datasets unless their licence permits redistribution.
