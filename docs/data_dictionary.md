# Data dictionary

## Clean land use table (`data/processed/land_use_clean_<date>.csv`)

One row = one land use permit application (one PermitNum).

| Column | Source field | Type | Meaning | Cleaning / notes |
|---|---|---|---|---|
| PermitNum | permitnum | text (ID) | SDCI tracking number of the permit | Spaces removed, uppercase; duplicates removed (keep first) |
| PermitClass | permitclass | text (nominal) | Project type: Multifamily, Single Family/Duplex, Commercial, Institutional, Industrial, Vacant Land | "N/A" → "Unknown" |
| PermitClassMapped | permitclassmapped | text (nominal) | Residential or Non-Residential | "N/A" → "Unknown"; determined by PermitClass |
| PermitTypeMapped | permittypemapped | text (nominal) | Master Use Permit or Early Design Guidance | — |
| PermitTypeDesc | permittypedesc | text (nominal) | Design review type, if any | Mostly empty for permits with a processing time, so not used in the analysis |
| StatusCurrent | statuscurrent | text (nominal) | Latest completed step of the permit | Changes over time; kept as is |
| StatusGroup | derived | text (nominal) | Finished, Issued, Stopped or In Review | Grouped from StatusCurrent |
| AppliedDate | applieddate | date | Date SDCI accepted the application as complete | 1900-01-01 and future dates → missing |
| IssuedDate | issueddate | date | Date the permit was issued | 1900-01-01 and future dates → missing |
| EstProjectCost | estprojectcost | number (ratio, $) | Applicant's estimated project cost | $0, $1 and above $5 billion → missing |
| HousingUnitsAdded | housingunitsadded | number (ratio) | Housing units the project adds | Negative → missing; blank means unknown, not zero |
| ProcessingDays | derived | number (ratio, days) | IssuedDate − AppliedDate | Missing if either date is missing or the permit was issued before it was applied |
| DateIssue | derived | true/false | Issued before applied | Flag only, row kept |
| AppliedYear | derived | number | Year of AppliedDate | — |

## Clean building permit table (`data/processed/building_permits_clean_<date>.csv`)

One row = one building permit linked to one land use permit.

| Column | Source field | Meaning |
|---|---|---|
| BPPermitNum | permitnum | Building permit number |
| RelatedMup | relatedmup | Land use (Master Use Permit) number; a cell with several numbers is split into several rows |
| BPClass, BPStatus | permitclass, statuscurrent | Project type and status of the building permit |
| BPIssuedDate, BPEstCost | issueddate, estprojectcost | Issued date and estimated cost |
| Matched | derived | True if RelatedMup exists in the land use table |

## Database (`db/permits.db`)

| Table | One row = | Primary key | Foreign key |
|---|---|---|---|
| permit_class | one project type | class_id | — |
| land_use_permit | one land use permit | permit_num | class_id → permit_class |
| building_permit | one building permit linked to one land use permit | (bp_permit_num, related_mup) | related_mup → land_use_permit(permit_num) |

Relationships: permit_class 1 ─< M land_use_permit 1 ─< M building_permit. Dates are stored as ISO text (YYYY-MM-DD) because SQLite has no date type. Processing days is not stored; it is calculated in SQL with `julianday()`.

## Survival analysis data (extension, made in `analysis.survival_data()`)

| Column | Meaning |
|---|---|
| duration | Processing days for issued permits; days waited so far (to the access date) for permits still in review |
| event | 1 = issued, 0 = still waiting (censored) |

Not included: stopped permits that were never issued, and permits whose status says issued or finished but that have no issued date.
