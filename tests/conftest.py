import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

ACCESS = "2026-11-16"


def record(num, cls="Multifamily", status="Completed", applied="2020-01-01T00:00:00.000",
           issued="2020-07-19T00:00:00.000", cost="1000000.0000", units="10", desc=None):
    r = {"permitnum": num, "permitclass": cls,
         "permitclassmapped": "Residential" if cls in ("Multifamily", "Single Family/Duplex") else "N/A",
         "permittypemapped": "Master Use Permit", "statuscurrent": status,
         "applieddate": applied, "issueddate": issued, "estprojectcost": cost, "housingunitsadded": units}
    if desc:
        r["permittypedesc"] = desc
    return r


@pytest.fixture
def raw():
    """A small raw table with one example of every problem the cleaning must fix."""
    rows = [
        record("3000001-LU"),                                                   # normal: 200 days
        record("3000001-LU"),                                                   # exact duplicate
        record(" 3000002-lu ", cls="Single Family/Duplex", issued="2020-04-10T00:00:00.000"),  # spaces, case
        record("3000003-LU", cls="N/A", cost="0.0000"),                         # N/A class, $0 cost
        record("3000004-LU", cost="1.0000", applied="1900-01-01T00:00:00.000"), # $1 cost, 1900 date
        record("3000005-LU", cost="25000000000.0000"),                          # impossible cost
        record("3000006-LU", applied="2021-01-01T00:00:00.000", issued="2020-01-01T00:00:00.000"),  # issued before applied
        record("3000007-LU", status="Corrections Required", issued=None),       # still in review
        record("3000008-LU", status="Withdrawn", issued=None),                  # stopped
        record("3000009-LU", cost="1,500,000.00"),                              # comma in number
    ]
    return pd.json_normalize(rows)
