import numpy as np
import pandas as pd
import pytest
from conftest import ACCESS

from permits import clean


@pytest.fixture
def cleaned(raw):
    return clean.clean_land_use(raw, ACCESS)


def row(df, num):
    return df.set_index("PermitNum").loc[num]


def test_duplicates_removed_and_ids_standardized(cleaned):
    assert cleaned["PermitNum"].is_unique
    assert "3000002-LU" in set(cleaned["PermitNum"])
    assert len(cleaned) == 9


def test_processing_days(cleaned):
    assert row(cleaned, "3000001-LU")["ProcessingDays"] == 200
    assert np.isnan(row(cleaned, "3000006-LU")["ProcessingDays"])      # issued before applied
    assert row(cleaned, "3000006-LU")["DateIssue"]
    assert np.isnan(row(cleaned, "3000007-LU")["ProcessingDays"])      # not issued yet


def test_placeholders_become_missing(cleaned):
    assert np.isnan(row(cleaned, "3000003-LU")["EstProjectCost"])      # $0
    assert np.isnan(row(cleaned, "3000004-LU")["EstProjectCost"])      # $1
    assert pd.isna(row(cleaned, "3000004-LU")["AppliedDate"])          # 1900
    assert np.isnan(row(cleaned, "3000005-LU")["EstProjectCost"])      # $25 billion


def test_commas_in_numbers(cleaned):
    # the Module 2 bug: values with commas were lost when converted
    assert row(cleaned, "3000009-LU")["EstProjectCost"] == 1_500_000


def test_categories(cleaned):
    assert row(cleaned, "3000003-LU")["PermitClass"] == "Unknown"
    assert row(cleaned, "3000007-LU")["StatusGroup"] == "In Review"
    assert row(cleaned, "3000008-LU")["StatusGroup"] == "Stopped"


def test_validation_passes(cleaned):
    assert clean.validate_clean(cleaned)


def test_validation_catches_problems(cleaned):
    broken = cleaned.copy()
    broken.loc[0, "ProcessingDays"] = -5
    with pytest.raises(AssertionError):
        clean.validate_clean(broken)


def test_fast_and_original_code_give_identical_results(raw):
    pd.testing.assert_frame_equal(clean.clean_land_use(raw, ACCESS, fast=True),
                                  clean.clean_land_use(raw, ACCESS, fast=False))


def test_building_permits_split_and_matched():
    bp_raw = pd.DataFrame({"permitnum": ["6000001-CN", "6000002-CN", "6000002-CN"],
                           "relatedmup": ["3000001-LU", "3000002-LU, 3000003-LU", "3000002-LU, 3000003-LU"]})
    bp = clean.clean_building(bp_raw, ["3000001-LU", "3000002-LU"])
    assert len(bp) == 3                                   # the list cell is split, the duplicate removed
    assert bp["Matched"].sum() == 2
