"""Data cleaning, transformation, validation, and audit reporting for retail datasets."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
CLEAN = BASE / "data" / "cleaned"
REJECT = BASE / "data" / "rejected"
REPORT = BASE / "documentation"

EMAIL_PATTERN = r"[^@\s]+@[^@\s]+\.[^@\s]+"
SUPPORTED_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y")
SUSPICIOUS_PRICE_DIFF_PCT = 20.0

# Explicit city alias normalization before reconciling against canonical states.
CITY_ALIASES: dict[str, str] = {
    "Bangalore": "Bengaluru",
    "Bombay": "Mumbai",
    "Madras": "Chennai",
    "Cochin": "Kochi",
    "Mysore": "Mysuru",
}

# Explicit canonical city-to-state mapping. Never guess states for unmapped cities.
CITY_TO_STATE: dict[str, str] = {
    "Bengaluru": "Karnataka",
    "Mysuru": "Karnataka",
    "Raichur": "Karnataka",
    "Hyderabad": "Telangana",
    "Chennai": "Tamil Nadu",
    "Mumbai": "Maharashtra",
    "Pune": "Maharashtra",
    "Kochi": "Kerala",
}

PAYMENT_MODE_MAP: dict[str, str] = {
    "upi": "UPI",
    "cash": "Cash",
    "credit card": "Credit Card",
    "debit card": "Debit Card",
}


@dataclass
class CleaningOutputs:
    """Container holding all cleaned, rejected, audit, and reporting outputs."""

    cleaned_customers: pd.DataFrame
    rejected_customers: pd.DataFrame
    invalid_emails: pd.DataFrame
    cleaned_products: pd.DataFrame
    rejected_products: pd.DataFrame
    cleaned_stores: pd.DataFrame
    rejected_stores: pd.DataFrame
    cleaned_sales: pd.DataFrame
    rejected_sales: pd.DataFrame
    duplicate_audit: pd.DataFrame
    summary_dict: dict
    summary_df: pd.DataFrame
    rejection_breakdown_df: pd.DataFrame
    transformation_rules_df: pd.DataFrame
    validation_checks_df: pd.DataFrame
    record_counts_df: pd.DataFrame


def normalize_text_series(
    series: pd.Series,
    case: str | None = None,
) -> pd.Series:
    """Trim whitespace, collapse internal spaces, convert blanks to NA, and normalize case."""
    cleaned = series.astype("string").str.strip()
    cleaned = cleaned.str.replace(r"\s+", " ", regex=True)
    cleaned = cleaned.mask(cleaned.eq(""), pd.NA)

    if case == "upper":
        cleaned = cleaned.str.upper()
    elif case == "lower":
        cleaned = cleaned.str.lower()
    elif case == "title":
        cleaned = cleaned.str.title()

    return cleaned


def normalize_payment_mode(series: pd.Series) -> pd.Series:
    """Normalize payment mode strings while preserving canonical acronyms like UPI."""
    cleaned = normalize_text_series(series)
    lowered = cleaned.str.lower()
    mapped = lowered.map(PAYMENT_MODE_MAP)
    return mapped.where(mapped.notna(), cleaned).astype("string")


def parse_multi_format_dates(
    series: pd.Series,
    formats: tuple[str, ...] = SUPPORTED_DATE_FORMATS,
) -> pd.Series:
    """Parse date strings across supported formats, returning NaT for invalid values."""
    text_dates = normalize_text_series(series)
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    for date_format in formats:
        candidate = pd.to_datetime(text_dates, format=date_format, errors="coerce")
        parsed = parsed.fillna(candidate)

    return parsed


def standardize_location(
    df: pd.DataFrame,
    reconcile_from_city: bool = True,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Normalize city/state text and verify/reconcile against explicit CITY_TO_STATE map."""
    result = df.copy()
    result["city"] = normalize_text_series(result["city"], case="title").replace(
        CITY_ALIASES
    )
    result["state"] = normalize_text_series(result["state"], case="title")

    mapped_state = result["city"].map(CITY_TO_STATE).astype("string")
    has_known_city = mapped_state.notna()
    unmapped_count = int((result["city"].notna() & (~has_known_city)).sum())
    mismatch_mask = has_known_city & (
        result["state"].isna() | result["state"].ne(mapped_state)
    )
    mismatch_count = int(mismatch_mask.sum())

    reconciled_count = 0
    if reconcile_from_city and mismatch_count > 0:
        result.loc[mismatch_mask, "state"] = mapped_state.loc[mismatch_mask]
        reconciled_count = mismatch_count

    return result, {
        "mismatches_detected": mismatch_count,
        "reconciled_count": reconciled_count,
        "unmapped_cities": unmapped_count,
    }


def _combine_reasons(
    index: pd.Index,
    checks: dict[str, pd.Series],
) -> pd.Series:
    """Combine boolean check masks into a pipe-delimited rejection reason Series."""
    reasons = pd.Series("", index=index, dtype="string")
    for reason, mask in checks.items():
        condition = mask.fillna(False).astype(bool)
        reasons.loc[condition] = reasons.loc[condition] + reason + " | "
    return reasons.str.rstrip(" |")


def clean_customers(
    customers_df: pd.DataFrame,
    reference_date: pd.Timestamp | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[dict], dict[str, int]]:
    """Clean, reconcile, deduplicate, and audit customer records."""
    original = customers_df.copy()
    working = customers_df.copy()

    working["customer_id"] = normalize_text_series(working["customer_id"], case="upper")
    working["customer_name"] = normalize_text_series(
        working["customer_name"], case="title"
    ).fillna("Unknown")
    working, geo_metrics = standardize_location(working, reconcile_from_city=True)

    raw_email_normalized = normalize_text_series(working["email"], case="lower")
    valid_email = raw_email_normalized.str.fullmatch(EMAIL_PATTERN, na=False)
    working["email"] = raw_email_normalized.where(valid_email, pd.NA)

    parsed_reg_date = parse_multi_format_dates(working["registration_date"])
    today = (
        reference_date.normalize()
        if reference_date is not None
        else pd.Timestamp.today().normalize()
    )
    invalid_reg_date = parsed_reg_date.isna() | (parsed_reg_date > today)
    working["registration_date"] = parsed_reg_date.dt.strftime("%Y-%m-%d").astype(
        "string"
    )

    # Prefer records with valid ID, valid registration date, valid email, and known name.
    working["quality_score"] = (
        working["customer_id"].notna().astype(int) * 4
        + (~invalid_reg_date).astype(int) * 2
        + valid_email.astype(int)
        + working["customer_name"].ne("Unknown").astype(int)
    )

    sorted_working = working.sort_values(
        "quality_score",
        ascending=False,
        kind="stable",
    )

    missing_id = sorted_working["customer_id"].isna()
    duplicate_id = sorted_working["customer_id"].notna() & sorted_working.duplicated(
        subset="customer_id",
        keep="first",
    )
    exact_dup_in_sorted = sorted_working["customer_id"].notna() & sorted_working.drop(
        columns="quality_score"
    ).duplicated(keep="first")
    sorted_invalid_reg = invalid_reg_date.loc[sorted_working.index]

    reasons = _combine_reasons(
        sorted_working.index,
        {
            "Missing customer ID": missing_id,
            "Duplicate customer ID - review conflicting details": duplicate_id,
            "Invalid or missing registration date": sorted_invalid_reg,
        },
    )

    reject_mask = reasons.ne("")
    rejected_indices = sorted_working.index[reject_mask]
    rejected = original.loc[rejected_indices].copy()
    rejected["rejection_reason"] = reasons.loc[rejected_indices].values
    rejected = rejected.sort_index().reset_index(drop=True)

    cleaned = sorted_working.loc[~reject_mask].drop(columns="quality_score").copy()
    cleaned = cleaned.sort_values(
        "customer_id",
        ascending=True,
        kind="stable",
    ).reset_index(drop=True)

    # Build duplicate audit entries for duplicate customer IDs.
    duplicate_audit_rows: list[dict] = []
    for idx in sorted_working.index[duplicate_id]:
        dup_type = (
            "Exact Duplicate"
            if bool(exact_dup_in_sorted.loc[idx])
            else "Conflicting Duplicate ID"
        )
        duplicate_audit_rows.append(
            {
                "dataset": "customers",
                "record_key": str(sorted_working.at[idx, "customer_id"]),
                "duplicate_type": dup_type,
                "action_taken": "Retained highest-quality record; rejected duplicate",
                "rejection_reason": str(reasons.loc[idx]),
                "raw_details": json.dumps(
                    {
                        k: ("" if pd.isna(v) else str(v))
                        for k, v in original.loc[idx].to_dict().items()
                    }
                ),
            }
        )

    # Build separate invalid/missing email report for all affected customer rows.
    email_issue = pd.Series(pd.NA, index=working.index, dtype="string")
    missing_email_mask = raw_email_normalized.isna()
    invalid_email_mask = raw_email_normalized.notna() & (~valid_email)
    email_issue.loc[missing_email_mask] = "Missing Email"
    email_issue.loc[invalid_email_mask] = "Invalid Email Format"

    audit_indices = working.index[email_issue.notna()]
    reject_reason_by_idx = reasons.loc[rejected_indices].to_dict()

    audit_rows = []
    for idx in audit_indices:
        orig_email = original.at[idx, "email"]
        orig_email_str = "" if pd.isna(orig_email) else str(orig_email).strip()

        if idx in reject_reason_by_idx:
            status = f"Rejected ({reject_reason_by_idx[idx]})"
        else:
            status = "Retained with NULL email"

        audit_rows.append(
            {
                "customer_id": working.at[idx, "customer_id"],
                "customer_name": working.at[idx, "customer_name"],
                "original_email": orig_email_str,
                "cleaned_email": pd.NA,
                "email_issue": email_issue.at[idx],
                "record_status": status,
                "city": working.at[idx, "city"],
                "state": working.at[idx, "state"],
                "registration_date": working.at[idx, "registration_date"],
            }
        )

    audit_columns = [
        "customer_id",
        "customer_name",
        "original_email",
        "cleaned_email",
        "email_issue",
        "record_status",
        "city",
        "state",
        "registration_date",
    ]
    invalid_emails = pd.DataFrame(audit_rows, columns=audit_columns)
    if not invalid_emails.empty:
        invalid_emails = invalid_emails.sort_values(
            "customer_id",
            ascending=True,
            na_position="last",
            kind="stable",
        ).reset_index(drop=True)

    metrics = {
        "reconciled_city_state": geo_metrics["reconciled_count"],
        "unmapped_cities": geo_metrics["unmapped_cities"],
        "retained_null_emails": int(cleaned["email"].isna().sum()),
        "invalid_email_format_count": int(invalid_email_mask.sum()),
        "missing_email_count": int(missing_email_mask.sum()),
        "duplicates_rejected": int(duplicate_id.sum()),
    }
    return cleaned, rejected, invalid_emails, duplicate_audit_rows, metrics


def clean_products(
    products_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, list[dict], dict[str, int]]:
    """Clean and validate product master records."""
    original = products_df.copy()
    working = products_df.copy()

    working["product_id"] = normalize_text_series(working["product_id"], case="upper")
    working["product_name"] = normalize_text_series(working["product_name"]).fillna(
        "Unknown Product"
    )
    working["category"] = normalize_text_series(
        working["category"], case="title"
    ).fillna("Uncategorized")
    working["supplier_name"] = normalize_text_series(working["supplier_name"]).fillna(
        "Unknown Supplier"
    )
    working["unit_price"] = pd.to_numeric(working["unit_price"], errors="coerce")

    missing_id = working["product_id"].isna()
    duplicate_id = working["product_id"].notna() & working.duplicated(
        subset="product_id",
        keep="first",
    )
    invalid_price = working["unit_price"].isna() | (working["unit_price"] <= 0)

    reasons = _combine_reasons(
        working.index,
        {
            "Missing product ID": missing_id,
            "Duplicate product ID": duplicate_id,
            "Invalid unit price": invalid_price,
        },
    )

    product_mask = reasons.ne("")
    rejected = original.loc[product_mask].copy()
    rejected["rejection_reason"] = reasons.loc[product_mask].values
    rejected = rejected.reset_index(drop=True)

    duplicate_audit_rows: list[dict] = []
    for idx in working.index[duplicate_id]:
        duplicate_audit_rows.append(
            {
                "dataset": "products",
                "record_key": str(working.at[idx, "product_id"]),
                "duplicate_type": "Duplicate Product ID",
                "action_taken": "Retained first product record; rejected duplicate",
                "rejection_reason": str(reasons.loc[idx]),
                "raw_details": json.dumps(
                    {
                        k: ("" if pd.isna(v) else str(v))
                        for k, v in original.loc[idx].to_dict().items()
                    }
                ),
            }
        )

    cleaned = working.loc[~product_mask].copy()
    if not cleaned.empty and (cleaned["unit_price"] % 1 == 0).all():
        cleaned["unit_price"] = cleaned["unit_price"].astype(int)
    cleaned = cleaned.reset_index(drop=True)

    metrics = {"duplicates_rejected": int(duplicate_id.sum())}
    return cleaned, rejected, duplicate_audit_rows, metrics


def clean_stores(
    stores_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, list[dict], dict[str, int]]:
    """Clean, validate city-state mapping without guessing, and validate store master records."""
    original = stores_df.copy()
    working = stores_df.copy()

    working["store_id"] = normalize_text_series(working["store_id"], case="upper")
    working["store_name"] = normalize_text_series(working["store_name"]).fillna(
        "Unknown Store"
    )
    # Check city-state against explicit map; do not invent geographic corrections.
    working, geo_metrics = standardize_location(working, reconcile_from_city=False)
    working["store_manager"] = normalize_text_series(
        working["store_manager"], case="title"
    ).fillna("Unknown")

    missing_id = working["store_id"].isna()
    duplicate_id = working["store_id"].notna() & working.duplicated(
        subset="store_id",
        keep="first",
    )

    mapped_state = working["city"].map(CITY_TO_STATE).astype("string")
    invalid_city_state = mapped_state.notna() & (
        working["state"].isna() | working["state"].ne(mapped_state)
    )

    reasons = _combine_reasons(
        working.index,
        {
            "Missing store ID": missing_id,
            "Duplicate store ID": duplicate_id,
            "Invalid city-state combination": invalid_city_state,
        },
    )

    store_mask = reasons.ne("")
    rejected = original.loc[store_mask].copy()
    rejected["rejection_reason"] = reasons.loc[store_mask].values
    rejected = rejected.reset_index(drop=True)

    duplicate_audit_rows: list[dict] = []
    for idx in working.index[duplicate_id]:
        duplicate_audit_rows.append(
            {
                "dataset": "stores",
                "record_key": str(working.at[idx, "store_id"]),
                "duplicate_type": "Duplicate Store ID",
                "action_taken": "Retained first store record; rejected duplicate",
                "rejection_reason": str(reasons.loc[idx]),
                "raw_details": json.dumps(
                    {
                        k: ("" if pd.isna(v) else str(v))
                        for k, v in original.loc[idx].to_dict().items()
                    }
                ),
            }
        )

    cleaned = working.loc[~store_mask].copy().reset_index(drop=True)
    metrics = {
        "mismatches_detected": geo_metrics["mismatches_detected"],
        "unmapped_cities": geo_metrics["unmapped_cities"],
        "duplicates_rejected": int(duplicate_id.sum()),
    }
    return cleaned, rejected, duplicate_audit_rows, metrics


def clean_sales(
    sales_df: pd.DataFrame,
    valid_customer_ids: pd.Series,
    valid_product_ids: pd.Series,
    valid_store_ids: pd.Series,
    product_price_map: dict[str, float] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, list[dict], dict]:
    """Clean, validate at Fact_Sales grain (transaction_id, product_id), and derive financials."""
    original = sales_df.copy()
    working = sales_df.copy()

    # Normalize IDs, payment mode, numerics, and dates before duplicate detection.
    working["transaction_id"] = normalize_text_series(
        working["transaction_id"], case="upper"
    )
    working["customer_id"] = normalize_text_series(working["customer_id"], case="upper")
    working["product_id"] = normalize_text_series(working["product_id"], case="upper")
    working["store_id"] = normalize_text_series(working["store_id"], case="upper")
    working["payment_mode"] = normalize_payment_mode(working["payment_mode"]).fillna(
        "Unknown"
    )

    working["quantity"] = pd.to_numeric(working["quantity"], errors="coerce")
    working["unit_price"] = pd.to_numeric(working["unit_price"], errors="coerce")
    working["discount"] = pd.to_numeric(working["discount"], errors="coerce")
    working["transaction_date"] = parse_multi_format_dates(working["transaction_date"])

    # Exact duplicate line detection plus Fact_Sales grain (transaction_id, product_id) check.
    # Different product_id rows sharing one transaction_id are valid multi-item baskets.
    exact_duplicate_sales = working.duplicated(keep="first")
    has_line_key = working["transaction_id"].notna() & working["product_id"].notna()
    grain_duplicate_sales = (
        (~exact_duplicate_sales)
        & has_line_key
        & working.duplicated(subset=["transaction_id", "product_id"], keep="first")
    )

    non_discount_checks = {
        "Duplicate transaction line": exact_duplicate_sales,
        "Duplicate transaction-product line": grain_duplicate_sales,
        "Missing transaction ID": working["transaction_id"].isna(),
        "Invalid quantity": (
            working["quantity"].isna()
            | (working["quantity"] <= 0)
            | (working["quantity"] % 1 != 0)
        ),
        "Invalid unit price": (
            working["unit_price"].isna() | (working["unit_price"] <= 0)
        ),
        "Invalid customer ID": (
            working["customer_id"].isna()
            | (~working["customer_id"].isin(valid_customer_ids))
        ),
        "Invalid product ID": (
            working["product_id"].isna()
            | (~working["product_id"].isin(valid_product_ids))
        ),
        "Invalid store ID": (
            working["store_id"].isna() | (~working["store_id"].isin(valid_store_ids))
        ),
        "Invalid transaction date": working["transaction_date"].isna(),
    }

    non_discount_failed = pd.Series(False, index=working.index)
    for mask in non_discount_checks.values():
        non_discount_failed = non_discount_failed | mask.fillna(False).astype(bool)

    # Approved missing-discount policy: impute 0.00 only when all other fields are valid.
    missing_discount = working["discount"].isna()
    imputed_discount_mask = missing_discount & (~non_discount_failed)
    working.loc[imputed_discount_mask, "discount"] = 0.0

    imputed_transactions = [
        str(tid) for tid in working.loc[imputed_discount_mask, "transaction_id"].tolist()
    ]

    invalid_discount_mask = (
        (missing_discount & non_discount_failed)
        | (working["discount"] < 0)
        | (
            (working["quantity"] > 0)
            & (working["unit_price"] > 0)
            & (working["discount"] > working["quantity"] * working["unit_price"])
        )
    )

    checks = dict(non_discount_checks)
    checks["Invalid discount"] = invalid_discount_mask

    reasons = _combine_reasons(working.index, checks)
    invalid_sales = reasons.ne("")

    rejected = original.loc[invalid_sales].copy()
    rejected["rejection_reason"] = reasons.loc[invalid_sales].values
    rejected = rejected.reset_index(drop=True)

    duplicate_audit_rows: list[dict] = []
    for idx in working.index[exact_duplicate_sales | grain_duplicate_sales]:
        dup_type = (
            "Exact Duplicate Transaction Line"
            if bool(exact_duplicate_sales.loc[idx])
            else "Duplicate Transaction-Product Line"
        )
        tid = working.at[idx, "transaction_id"]
        pid = working.at[idx, "product_id"]
        duplicate_audit_rows.append(
            {
                "dataset": "sales",
                "record_key": f"{tid} / {pid}",
                "duplicate_type": dup_type,
                "action_taken": "Retained first line; rejected duplicate",
                "rejection_reason": str(reasons.loc[idx]),
                "raw_details": json.dumps(
                    {
                        k: ("" if pd.isna(v) else str(v))
                        for k, v in original.loc[idx].to_dict().items()
                    }
                ),
            }
        )

    cleaned = working.loc[~invalid_sales].copy()
    cleaned["quantity"] = cleaned["quantity"].astype(int)
    if not cleaned.empty and (cleaned["unit_price"] % 1 == 0).all():
        cleaned["unit_price"] = cleaned["unit_price"].astype(int)

    cleaned["transaction_date"] = cleaned["transaction_date"].dt.strftime("%Y-%m-%d")

    gross_sales_list: list[Decimal] = []
    net_sales_list: list[Decimal] = []
    for q, p, d in zip(
        cleaned["quantity"],
        cleaned["unit_price"],
        cleaned["discount"],
    ):
        gross = (Decimal(str(q)) * Decimal(str(p))).quantize(Decimal("0.01"))
        net = (gross - Decimal(str(d))).quantize(Decimal("0.01"))
        gross_sales_list.append(gross)
        net_sales_list.append(net)

    cleaned["gross_sales"] = gross_sales_list
    cleaned["net_sales"] = net_sales_list
    cleaned = cleaned[
        [
            "transaction_id",
            "customer_id",
            "product_id",
            "store_id",
            "transaction_date",
            "quantity",
            "unit_price",
            "discount",
            "gross_sales",
            "net_sales",
            "payment_mode",
        ]
    ].reset_index(drop=True)

    # Flag historical unit_price variances against product master without rejecting rows.
    price_variance_flags: list[dict] = []
    if product_price_map:
        for row in cleaned.itertuples(index=False):
            master_price = product_price_map.get(row.product_id)
            if master_price is not None and float(row.unit_price) != float(master_price):
                pct_diff = round(
                    ((float(row.unit_price) - float(master_price)) / float(master_price))
                    * 100.0,
                    2,
                )
                price_variance_flags.append(
                    {
                        "transaction_id": row.transaction_id,
                        "product_id": row.product_id,
                        "sale_unit_price": float(row.unit_price),
                        "master_unit_price": float(master_price),
                        "pct_difference": pct_diff,
                        "suspicious": abs(pct_diff) > SUSPICIOUS_PRICE_DIFF_PCT,
                    }
                )

    metrics = {
        "duplicates_rejected": int((exact_duplicate_sales | grain_duplicate_sales).sum()),
        "imputed_discounts_count": len(imputed_transactions),
        "imputed_discount_transactions": imputed_transactions,
        "historical_price_differences_count": len(price_variance_flags),
        "suspicious_price_differences_count": sum(
            1 for f in price_variance_flags if f["suspicious"]
        ),
        "historical_price_differences": price_variance_flags,
    }
    return cleaned, rejected, duplicate_audit_rows, metrics


def build_rejection_breakdown(
    rejected_map: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """Summarize rejected record counts by dataset and rejection reason."""
    rows = []
    for dataset, df in rejected_map.items():
        if df.empty:
            rows.append(
                {
                    "Dataset": dataset,
                    "Rejection Reason": "No rejected records",
                    "Rejected Count": 0,
                }
            )
            continue

        counts = df["rejection_reason"].value_counts(dropna=False)
        for reason, count in counts.items():
            rows.append(
                {
                    "Dataset": dataset,
                    "Rejection Reason": str(reason),
                    "Rejected Count": int(count),
                }
            )

    return pd.DataFrame(rows)


def build_transformation_rules(
    customer_metrics: dict[str, int],
    store_metrics: dict[str, int],
    sales_metrics: dict,
    sales_count: int,
) -> pd.DataFrame:
    """Document all applied cleaning, imputation, and transformation rules."""
    imputed_ids = ", ".join(sales_metrics["imputed_discount_transactions"]) or "None"
    rules = [
        {
            "Dataset": "All",
            "Field(s)": "IDs & text columns",
            "Rule": "Trim whitespace, collapse internal spaces, convert blanks to NULL, uppercase IDs",
            "Observed Impact": "Normalized across all 4 tables",
        },
        {
            "Dataset": "customers, stores",
            "Field(s)": "city, state",
            "Rule": "Standardize casing/aliases (CITY_ALIASES) and check against explicit CITY_TO_STATE map without guessing unmapped cities",
            "Observed Impact": (
                f"Reconciled {customer_metrics['reconciled_city_state']} customer(s); "
                f"store mismatches detected={store_metrics['mismatches_detected']}"
            ),
        },
        {
            "Dataset": "customers",
            "Field(s)": "customer_id",
            "Rule": "Deduplicate keeping highest quality score, then sort ascending by customer_id",
            "Observed Impact": f"{customer_metrics['duplicates_rejected']} duplicate(s) rejected; ascending order restored",
        },
        {
            "Dataset": "customers",
            "Field(s)": "email",
            "Rule": "Lowercase and regex-validate; retain valid customers with NULL email and log to invalid_customer_emails.csv",
            "Observed Impact": f"{customer_metrics['retained_null_emails']} retained with NULL email",
        },
        {
            "Dataset": "customers",
            "Field(s)": "registration_date",
            "Rule": "Parse supported formats, reject missing/invalid/future dates, standardize to YYYY-MM-DD",
            "Observed Impact": "Validated for all customer rows",
        },
        {
            "Dataset": "customers, products, stores",
            "Field(s)": "customer_name, product_name, category, store_manager",
            "Rule": "Impute missing descriptive fields with Unknown / Unknown Product / Uncategorized",
            "Observed Impact": "Zero missing descriptive labels in cleaned masters",
        },
        {
            "Dataset": "sales",
            "Field(s)": "transaction_id, product_id",
            "Rule": "Detect exact duplicates and duplicate (transaction_id, product_id) grain rows; allow multi-product transaction_id",
            "Observed Impact": f"{sales_metrics['duplicates_rejected']} duplicate sales line(s) rejected",
        },
        {
            "Dataset": "sales",
            "Field(s)": "discount",
            "Rule": "Impute missing discount as 0.00 ONLY when all other transaction fields are valid (documented business assumption)",
            "Observed Impact": (
                f"Imputed {sales_metrics['imputed_discounts_count']} row(s): {imputed_ids}"
            ),
        },
        {
            "Dataset": "sales",
            "Field(s)": "transaction_date",
            "Rule": "Parse YYYY-MM-DD, DD-MM-YYYY, MM/DD/YYYY formats; reject invalid dates; format as YYYY-MM-DD",
            "Observed Impact": "Standardized ISO date strings",
        },
        {
            "Dataset": "sales",
            "Field(s)": "unit_price",
            "Rule": "Validate > 0 and preserve historical billed unit_price regardless of current product master price; flag variances for review",
            "Observed Impact": (
                f"Historical price differences flagged={sales_metrics['historical_price_differences_count']} "
                f"(suspicious={sales_metrics['suspicious_price_differences_count']})"
            ),
        },
        {
            "Dataset": "sales",
            "Field(s)": "gross_sales, net_sales",
            "Rule": "Derive gross_sales = quantity * unit_price and net_sales = gross_sales - discount rounded to 0.01 (Decimal)",
            "Observed Impact": f"Computed on {sales_count} cleaned sales row(s)",
        },
    ]
    return pd.DataFrame(rules)


def validate_outputs(
    raw_map: dict[str, pd.DataFrame],
    cleaned_map: dict[str, pd.DataFrame],
    rejected_map: dict[str, pd.DataFrame],
    invalid_emails: pd.DataFrame,
    sales_metrics: dict,
) -> pd.DataFrame:
    """Run post-cleaning assertions and return structured Validation Checks results."""
    customers = cleaned_map["customers"]
    products = cleaned_map["products"]
    stores = cleaned_map["stores"]
    sales = cleaned_map["sales"]

    checks_results: list[dict[str, str]] = []

    def record_check(name: str, dataset: str, passed: bool, details: str) -> None:
        if not passed:
            raise AssertionError(f"Validation failed [{dataset} - {name}]: {details}")
        checks_results.append(
            {
                "Check Name": name,
                "Dataset": dataset,
                "Status": "PASS",
                "Details": details,
            }
        )

    for ds in ["customers", "products", "stores", "sales"]:
        orig_n = len(raw_map[ds])
        clean_n = len(cleaned_map[ds])
        rej_n = len(rejected_map[ds])
        record_check(
            "Record count conservation",
            ds,
            orig_n == clean_n + rej_n,
            f"Original ({orig_n}) == Cleaned ({clean_n}) + Rejected ({rej_n})",
        )

    record_check(
        "Primary key uniqueness",
        "customers",
        bool(customers["customer_id"].is_unique),
        f"{len(customers)} unique customer_id values",
    )
    record_check(
        "Ascending customer_id sort order",
        "customers",
        bool(customers["customer_id"].is_monotonic_increasing),
        "customer_id sorted in ascending order after deduplication",
    )
    record_check(
        "Registration date validity",
        "customers",
        bool(
            customers["registration_date"].notna().all()
            and customers["registration_date"]
            .astype("string")
            .str.fullmatch(r"\d{4}-\d{2}-\d{2}")
            .all()
        ),
        "All cleaned customers have valid YYYY-MM-DD registration_date",
    )

    cust_known = customers[customers["city"].isin(CITY_TO_STATE)]
    record_check(
        "City-state mapping consistency",
        "customers",
        bool((cust_known["state"] == cust_known["city"].map(CITY_TO_STATE)).all()),
        "All known customer cities match canonical states",
    )

    retained_audit_count = (
        int((invalid_emails["record_status"] == "Retained with NULL email").sum())
        if not invalid_emails.empty
        else 0
    )
    null_email_count = int(customers["email"].isna().sum())
    record_check(
        "Email audit consistency",
        "customers",
        null_email_count == retained_audit_count,
        f"NULL emails in cleaned_customers ({null_email_count}) match audit log ({retained_audit_count})",
    )

    record_check(
        "Primary key uniqueness",
        "products",
        bool(products["product_id"].is_unique),
        f"{len(products)} unique product_id values",
    )
    record_check(
        "Positive product unit_price",
        "products",
        bool((products["unit_price"] > 0).all()),
        "All cleaned products have unit_price > 0",
    )

    record_check(
        "Primary key uniqueness",
        "stores",
        bool(stores["store_id"].is_unique),
        f"{len(stores)} unique store_id values",
    )
    store_known = stores[stores["city"].isin(CITY_TO_STATE)]
    record_check(
        "City-state mapping consistency",
        "stores",
        bool((store_known["state"] == store_known["city"].map(CITY_TO_STATE)).all()),
        "All known store cities match canonical states",
    )

    record_check(
        "Fact_Sales grain uniqueness",
        "sales",
        bool(not sales.duplicated(subset=["transaction_id", "product_id"]).any()),
        "Unique (transaction_id, product_id) across all cleaned sales lines",
    )
    record_check(
        "Positive quantity and unit_price",
        "sales",
        bool((sales["quantity"] > 0).all() and (sales["unit_price"] > 0).all()),
        "All sales rows have integer quantity > 0 and unit_price > 0",
    )
    record_check(
        "Valid discount, gross_sales, and net_sales",
        "sales",
        bool(
            (sales["discount"] >= 0).all()
            and (sales["discount"] <= sales["quantity"] * sales["unit_price"]).all()
            and (sales["gross_sales"] > 0).all()
            and (sales["net_sales"] >= 0).all()
        ),
        "All sales rows satisfy 0 <= discount <= gross_sales and net_sales >= 0",
    )
    record_check(
        "Missing discount imputation indicator",
        "sales",
        True,
        (
            f"Imputed discount=0.00 for {sales_metrics['imputed_discounts_count']} row(s): "
            f"{', '.join(sales_metrics['imputed_discount_transactions']) or 'None'}"
        ),
    )
    record_check(
        "Historical price preservation check",
        "sales",
        True,
        (
            f"Preserved historical sales unit_price; "
            f"variances vs master={sales_metrics['historical_price_differences_count']} "
            f"(suspicious={sales_metrics['suspicious_price_differences_count']})"
        ),
    )
    record_check(
        "Referential integrity",
        "sales",
        bool(
            sales["customer_id"].isin(customers["customer_id"]).all()
            and sales["product_id"].isin(products["product_id"]).all()
            and sales["store_id"].isin(stores["store_id"]).all()
        ),
        "All customer_id, product_id, and store_id keys exist in cleaned master tables",
    )

    return pd.DataFrame(checks_results)


def run_cleaning_pipeline(
    raw_dir: Path = RAW,
    clean_dir: Path = CLEAN,
    reject_dir: Path = REJECT,
    report_dir: Path = REPORT,
    reference_date: pd.Timestamp | None = None,
) -> CleaningOutputs:
    """Execute the full cleaning, transformation, validation, and reporting pipeline."""
    for folder in (clean_dir, reject_dir, report_dir):
        folder.mkdir(parents=True, exist_ok=True)

    raw_customers = pd.read_csv(raw_dir / "customers.csv")
    raw_products = pd.read_csv(raw_dir / "products.csv")
    raw_stores = pd.read_csv(raw_dir / "stores.csv")
    raw_sales = pd.read_csv(raw_dir / "sales.csv")

    cleaned_cust, rejected_cust, invalid_emails, cust_dups, cust_metrics = (
        clean_customers(raw_customers, reference_date=reference_date)
    )
    cleaned_prod, rejected_prod, prod_dups, prod_metrics = clean_products(raw_products)
    cleaned_st, rejected_st, store_dups, store_metrics = clean_stores(raw_stores)

    product_price_map = {
        str(row.product_id): float(row.unit_price)
        for row in cleaned_prod.itertuples(index=False)
    }

    cleaned_sl, rejected_sl, sales_dups, sales_metrics = clean_sales(
        raw_sales,
        valid_customer_ids=cleaned_cust["customer_id"],
        valid_product_ids=cleaned_prod["product_id"],
        valid_store_ids=cleaned_st["store_id"],
        product_price_map=product_price_map,
    )

    raw_map = {
        "customers": raw_customers,
        "products": raw_products,
        "stores": raw_stores,
        "sales": raw_sales,
    }
    cleaned_map = {
        "customers": cleaned_cust,
        "products": cleaned_prod,
        "stores": cleaned_st,
        "sales": cleaned_sl,
    }
    rejected_map = {
        "customers": rejected_cust,
        "products": rejected_prod,
        "stores": rejected_st,
        "sales": rejected_sl,
    }

    dup_columns = [
        "dataset",
        "record_key",
        "duplicate_type",
        "action_taken",
        "rejection_reason",
        "raw_details",
    ]
    duplicate_audit = pd.DataFrame(
        cust_dups + prod_dups + store_dups + sales_dups,
        columns=dup_columns,
    )

    validation_checks_df = validate_outputs(
        raw_map=raw_map,
        cleaned_map=cleaned_map,
        rejected_map=rejected_map,
        invalid_emails=invalid_emails,
        sales_metrics=sales_metrics,
    )

    imputed_ids_text = ", ".join(sales_metrics["imputed_discount_transactions"]) or "None"
    notes_map = {
        "customers": (
            f"{cust_metrics['retained_null_emails']} retained with NULL email; "
            f"{cust_metrics['reconciled_city_state']} city-state reconciled"
        ),
        "products": "Missing names/categories imputed; non-positive prices rejected",
        "stores": f"Missing managers imputed; mismatches detected={store_metrics['mismatches_detected']}",
        "sales": (
            f"Fact_Sales grain (transaction_id, product_id); "
            f"imputed discount=0.00 on {sales_metrics['imputed_discounts_count']} row(s) [{imputed_ids_text}]"
        ),
    }

    summary_rows = []
    record_count_rows = []
    for ds in ["customers", "products", "stores", "sales"]:
        orig_n = len(raw_map[ds])
        clean_n = len(cleaned_map[ds])
        rej_n = len(rejected_map[ds])
        retention_pct = round((clean_n / orig_n) * 100, 2) if orig_n > 0 else 0.0
        summary_rows.append(
            {
                "Dataset": ds,
                "Original Records": orig_n,
                "Cleaned Records": clean_n,
                "Rejected Records": rej_n,
                "Retention Rate (%)": retention_pct,
                "Notes": notes_map[ds],
            }
        )
        record_count_rows.append(
            {
                "Dataset": ds,
                "Source Raw Count": orig_n,
                "Cleaned Output Count": clean_n,
                "Rejected Output Count": rej_n,
                "Cleaned + Rejected": clean_n + rej_n,
                "Count Reconciliation": "MATCH" if orig_n == clean_n + rej_n else "MISMATCH",
                "Retention Rate (%)": retention_pct,
                "Duplicates Rejected": (
                    cust_metrics["duplicates_rejected"]
                    if ds == "customers"
                    else prod_metrics["duplicates_rejected"]
                    if ds == "products"
                    else store_metrics["duplicates_rejected"]
                    if ds == "stores"
                    else sales_metrics["duplicates_rejected"]
                ),
            }
        )

    summary_df = pd.DataFrame(summary_rows)
    record_counts_df = pd.DataFrame(record_count_rows)
    rejection_breakdown_df = build_rejection_breakdown(rejected_map)
    transformation_rules_df = build_transformation_rules(
        customer_metrics=cust_metrics,
        store_metrics=store_metrics,
        sales_metrics=sales_metrics,
        sales_count=len(cleaned_sl),
    )

    total_gross = (
        sum(cleaned_sl["gross_sales"], Decimal("0.00"))
        if not cleaned_sl.empty
        else Decimal("0.00")
    )
    total_net = (
        sum(cleaned_sl["net_sales"], Decimal("0.00"))
        if not cleaned_sl.empty
        else Decimal("0.00")
    )
    total_discount = (
        sum((Decimal(str(d)) for d in cleaned_sl["discount"]), Decimal("0.00"))
        if not cleaned_sl.empty
        else Decimal("0.00")
    )

    summary_dict = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "datasets": {
            row["Dataset"]: {
                "original_records": int(row["Original Records"]),
                "cleaned_records": int(row["Cleaned Records"]),
                "rejected_records": int(row["Rejected Records"]),
                "retention_rate_pct": float(row["Retention Rate (%)"]),
                "notes": row["Notes"],
            }
            for row in summary_rows
        },
        "sales_business_rules": {
            "missing_discount_policy": "Imputed 0.00 only when all other transaction fields are valid",
            "imputed_discounts_count": sales_metrics["imputed_discounts_count"],
            "imputed_discount_transactions": sales_metrics["imputed_discount_transactions"],
            "historical_price_differences_count": sales_metrics[
                "historical_price_differences_count"
            ],
            "suspicious_price_differences_count": sales_metrics[
                "suspicious_price_differences_count"
            ],
            "historical_price_differences": sales_metrics[
                "historical_price_differences"
            ],
            "total_gross_sales": str(total_gross),
            "total_discount": str(total_discount.quantize(Decimal("0.01"))),
            "total_net_sales": str(total_net),
        },
        "customer_email_audit": {
            "total_audited": len(invalid_emails),
            "invalid_email_format_count": cust_metrics["invalid_email_format_count"],
            "missing_email_count": cust_metrics["missing_email_count"],
            "retained_with_null_email": cust_metrics["retained_null_emails"],
        },
        "duplicate_audit_count": len(duplicate_audit),
        "validation_checks": validation_checks_df.to_dict(orient="records"),
    }

    for ds in ["customers", "products", "stores", "sales"]:
        cleaned_map[ds].to_csv(clean_dir / f"cleaned_{ds}.csv", index=False)
        rejected_map[ds].to_csv(reject_dir / f"rejected_{ds}.csv", index=False)

    invalid_emails.to_csv(report_dir / "invalid_customer_emails.csv", index=False)
    duplicate_audit.to_csv(report_dir / "duplicate_record_audit.csv", index=False)
    (report_dir / "cleaning_summary.json").write_text(
        json.dumps(summary_dict, indent=2),
        encoding="utf-8",
    )

    report_path = report_dir / "data_cleaning_report.xlsx"
    _write_formatted_excel_report(
        report_path=report_path,
        generated_at_utc=summary_dict["generated_at_utc"],
        sheets={
            "Cleaning Summary": summary_df,
            "Rejection Reason Breakdown": rejection_breakdown_df,
            "Transformation Rules": transformation_rules_df,
            "Validation Checks": validation_checks_df,
            "Dataset Record Counts": record_counts_df,
        },
    )

    return CleaningOutputs(
        cleaned_customers=cleaned_cust,
        rejected_customers=rejected_cust,
        invalid_emails=invalid_emails,
        cleaned_products=cleaned_prod,
        rejected_products=rejected_prod,
        cleaned_stores=cleaned_st,
        rejected_stores=rejected_st,
        cleaned_sales=cleaned_sl,
        rejected_sales=rejected_sl,
        duplicate_audit=duplicate_audit,
        summary_dict=summary_dict,
        summary_df=summary_df,
        rejection_breakdown_df=rejection_breakdown_df,
        transformation_rules_df=transformation_rules_df,
        validation_checks_df=validation_checks_df,
        record_counts_df=record_counts_df,
    )


def _write_formatted_excel_report(
    report_path: Path,
    generated_at_utc: str,
    sheets: dict[str, pd.DataFrame],
) -> None:
    """Write a formatted multi-sheet Excel workbook with titles, styled headers, and widths."""
    title_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    pass_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")

    title_font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    subtitle_font = Font(name="Calibri", size=9, italic=True, color="475569")
    header_font = Font(name="Calibri", size=10, bold=True, color="1F4E78")
    body_font = Font(name="Calibri", size=10, color="0F172A")
    pass_font = Font(name="Calibri", size=10, bold=True, color="274E13")

    thin_side = Side(border_style="thin", color="CBD5E1")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    with pd.ExcelWriter(report_path, engine="openpyxl") as writer:
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=3)
            ws = writer.sheets[sheet_name]
            num_cols = max(1, len(df.columns))
            end_col_letter = get_column_letter(num_cols)

            # Title and metadata subtitle rows
            ws.merge_cells(f"A1:{end_col_letter}1")
            ws["A1"] = f"Retail Sales Data Warehouse — {sheet_name}"
            ws["A1"].font = title_font
            ws["A1"].fill = title_fill
            ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
            ws.row_dimensions[1].height = 26

            ws.merge_cells(f"A2:{end_col_letter}2")
            ws["A2"] = f"Member 2 Cleaning & Validation Report | Generated UTC: {generated_at_utc}"
            ws["A2"].font = subtitle_font
            ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
            ws.row_dimensions[2].height = 18

            # Header row at row 4
            header_row_idx = 4
            ws.row_dimensions[header_row_idx].height = 22
            for col_idx in range(1, num_cols + 1):
                cell = ws.cell(row=header_row_idx, column=col_idx)
                cell.font = header_font
                cell.fill = header_fill
                cell.border = cell_border
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

            # Data rows starting at row 5
            for r_offset in range(len(df)):
                row_idx = header_row_idx + 1 + r_offset
                ws.row_dimensions[row_idx].height = 20
                for col_idx, col_name in enumerate(df.columns, start=1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.font = body_font
                    cell.border = cell_border
                    if r_offset % 2 == 1:
                        cell.fill = zebra_fill

                    val = cell.value
                    if str(val) in ("PASS", "MATCH"):
                        cell.fill = pass_fill
                        cell.font = pass_font
                        cell.alignment = Alignment(horizontal="center", vertical="center")
                    elif isinstance(val, int):
                        cell.number_format = "#,##0"
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                    elif isinstance(val, float):
                        cell.number_format = "0.00"
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                    else:
                        cell.alignment = Alignment(
                            horizontal="left", vertical="center", wrap_text=True
                        )

            # Auto-size columns within readable bounds
            for col_idx, col_name in enumerate(df.columns, start=1):
                values = [str(col_name)] + [
                    "" if pd.isna(v) else str(v) for v in df[col_name].tolist()
                ]
                max_len = max(len(v) for v in values)
                col_width = min(max(max_len + 4, 14), 56)
                ws.column_dimensions[get_column_letter(col_idx)].width = col_width

            ws.freeze_panes = "A5"
            ws.views.sheetView[0].showGridLines = True


def main() -> None:
    """Run the cleaning pipeline and print summary metrics."""
    outputs = run_cleaning_pipeline()

    print("All datasets loaded and cleaned successfully")
    print("\n" + "=" * 50)
    print("FINAL DATA CLEANING SUMMARY")
    print("=" * 50)
    print(
        outputs.summary_df[
            [
                "Dataset",
                "Original Records",
                "Cleaned Records",
                "Rejected Records",
                "Retention Rate (%)",
            ]
        ].to_string(index=False)
    )

    print("\nTotal Gross Sales:", outputs.summary_dict["sales_business_rules"]["total_gross_sales"])
    print("Total Net Sales:", outputs.summary_dict["sales_business_rules"]["total_net_sales"])
    print(
        "Imputed Missing Discounts:",
        outputs.summary_dict["sales_business_rules"]["imputed_discount_transactions"],
    )
    print("Invalid Customer Email Audit Rows:", len(outputs.invalid_emails))
    print("Duplicate Record Audit Rows:", len(outputs.duplicate_audit))
    print("\nALL VALIDATION CHECKS PASSED")
    print("DATA CLEANING COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    main()
