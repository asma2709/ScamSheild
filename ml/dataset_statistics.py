"""Dataset statistics and visualization generator for ScamShield AI (Phase 5).

Computes real empirical statistics from the cleaned unified dataset and saves
Matplotlib charts plus JSON/Markdown reports in `ml/reports/`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from preprocessing import DEFAULT_CLEANING_REPORT_PATH, DEFAULT_PROCESSED_PATH

REPORTS_DIR = Path(__file__).resolve().parent / "reports"
DEFAULT_STATS_JSON = REPORTS_DIR / "dataset_statistics.json"
DEFAULT_STATS_MD = REPORTS_DIR / "dataset_statistics.md"


def compute_statistics(df: pd.DataFrame, cleaning_report: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute comprehensive dataset statistics from a cleaned unified DataFrame."""
    total = int(len(df))
    legit_count = int((df["label"] == 0).sum()) if "label" in df.columns else 0
    fraud_count = int((df["label"] == 1).sum()) if "label" in df.columns else 0
    imbalance_ratio = round(legit_count / fraud_count, 2) if fraud_count > 0 else None

    type_counts = {str(k): int(v) for k, v in df["opportunity_type"].value_counts().items()} if "opportunity_type" in df.columns else {}
    crosstab: dict[str, dict[str, int]] = {}
    if "opportunity_type" in df.columns and "label" in df.columns:
        ct = pd.crosstab(df["opportunity_type"], df["label"])
        for opp_type, row in ct.iterrows():
            crosstab[str(opp_type)] = {
                "legitimate": int(row.get(0, 0)),
                "fraudulent": int(row.get(1, 0)),
                "total": int(row.get(0, 0) + row.get(1, 0)),
            }

    missing_summary: dict[str, dict[str, Any]] = {}
    for col in df.columns:
        blank = df[col].isna() | df[col].astype(str).str.strip().eq("")
        miss_count = int(blank.sum())
        missing_summary[col] = {
            "missing_count": miss_count,
            "missing_pct": round((miss_count / total) * 100.0, 2) if total else 0.0,
        }

    source_dist = {str(k): int(v) for k, v in df["source_dataset"].value_counts().items()} if "source_dataset" in df.columns else {}

    # Description word length statistics by class
    word_counts = df["cleaned_description"].fillna("").astype(str).str.split().str.len() if "cleaned_description" in df.columns else pd.Series([], dtype=int)
    length_stats: dict[str, Any] = {}
    if not word_counts.empty and "label" in df.columns:
        for lbl_val, lbl_name in ((0, "legitimate"), (1, "fraudulent")):
            sub = word_counts[df["label"] == lbl_val]
            if not sub.empty:
                length_stats[lbl_name] = {
                    "min_words": int(sub.min()),
                    "median_words": float(sub.median()),
                    "mean_words": round(float(sub.mean()), 2),
                    "p95_words": float(sub.quantile(0.95)),
                    "max_words": int(sub.max()),
                }

    duplicate_summary = {
        "duplicate_records_removed_during_cleaning": int(cleaning_report.get("removed_duplicate_records", 0)) if cleaning_report else 0,
        "conflicting_label_duplicates_removed": int(cleaning_report.get("removed_conflicting_label_duplicates", 0)) if cleaning_report else 0,
        "remaining_duplicate_title_description_pairs": int(df.duplicated(subset=["cleaned_title", "cleaned_description"]).sum()) if {"cleaned_title", "cleaned_description"}.issubset(df.columns) else 0,
        "unique_description_fingerprints": int(df["description_fingerprint"].nunique()) if "description_fingerprint" in df.columns else total,
        "shared_descriptions_across_distinct_titles": int(total - df["description_fingerprint"].nunique()) if "description_fingerprint" in df.columns else 0,
    }

    return {
        "total_records": total,
        "legitimate_count": legit_count,
        "fraudulent_count": fraud_count,
        "legitimate_pct": round((legit_count / total) * 100.0, 2) if total else 0.0,
        "fraudulent_pct": round((fraud_count / total) * 100.0, 2) if total else 0.0,
        "class_imbalance_ratio_legit_to_fraud": imbalance_ratio,
        "opportunity_type_distribution": type_counts,
        "opportunity_type_by_class": crosstab,
        "missing_values_summary": missing_summary,
        "duplicate_summary": duplicate_summary,
        "source_distribution": source_dist,
        "description_word_length_stats": length_stats,
        "cleaning_audit": cleaning_report or {},
    }


def generate_charts(df: pd.DataFrame, stats: dict[str, Any], output_dir: Path = REPORTS_DIR) -> list[str]:
    """Generate Matplotlib visualization PNGs from actual dataset statistics."""
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-darkgrid")
    saved_files: list[str] = []

    # 1. Class distribution chart
    fig, ax = plt.subplots(figsize=(6.5, 4.5), dpi=150)
    labels = ["Legitimate (0)", "Fraudulent (1)"]
    counts = [stats["legitimate_count"], stats["fraudulent_count"]]
    colors = ["#22C55E", "#EF4444"]
    bars = ax.bar(labels, counts, color=colors, width=0.52, edgecolor="#1E293B")
    ax.set_title("ScamShield AI – Class Distribution (Real Collected Data)", fontweight="bold", pad=12)
    ax.set_ylabel("Number of Records")
    total = max(1, stats["total_records"])
    for bar, count in zip(bars, counts):
        pct = (count / total) * 100.0
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + total * 0.015,
                f"{count:,}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_ylim(0, max(counts) * 1.18 if counts else 1)
    fig.tight_layout()
    p1 = output_dir / "class_distribution.png"
    fig.savefig(p1)
    plt.close(fig)
    saved_files.append(p1.name)

    # 2. Job vs Internship distribution by class
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    by_class = stats["opportunity_type_by_class"]
    types = [t for t in ("Job", "Internship") if t in by_class]
    legit_vals = [by_class[t]["legitimate"] for t in types]
    fraud_vals = [by_class[t]["fraudulent"] for t in types]
    x = range(len(types))
    w = 0.34
    b1 = ax.bar([i - w / 2 for i in x], legit_vals, width=w, label="Legitimate (0)", color="#22C55E")
    b2 = ax.bar([i + w / 2 for i in x], fraud_vals, width=w, label="Fraudulent (1)", color="#EF4444")
    ax.set_xticks(list(x))
    ax.set_xticklabels(types)
    ax.set_ylabel("Number of Records")
    ax.set_title("Opportunity Category vs. Class Distribution (Job & Internship Only)", fontweight="bold", pad=12)
    ax.legend()
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + max(legit_vals + fraud_vals + [1]) * 0.015,
                f"{int(h):,}", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylim(0, max(legit_vals + fraud_vals + [1]) * 1.16)
    fig.tight_layout()
    p2 = output_dir / "opportunity_type_distribution.png"
    fig.savefig(p2)
    plt.close(fig)
    saved_files.append(p2.name)

    # 3. Missing values summary (top columns with missingness)
    miss_items = [(col, info["missing_pct"]) for col, info in stats["missing_values_summary"].items() if info["missing_pct"] > 0]
    miss_items.sort(key=lambda item: item[1], reverse=True)
    if miss_items:
        cols, pcts = zip(*miss_items[:15])
        fig, ax = plt.subplots(figsize=(8, max(4, 0.38 * len(cols) + 1.2)), dpi=150)
        y_pos = range(len(cols))
        ax.barh(list(y_pos), pcts, color="#3B82F6", edgecolor="#1E293B")
        ax.set_yticks(list(y_pos))
        ax.set_yticklabels(cols, fontsize=8.5)
        ax.invert_yaxis()
        ax.set_xlabel("Missing / Unavailable (%)")
        ax.set_xlim(0, 108)
        ax.set_title("Missing or Unavailable Fields in Unified Cleaned Dataset", fontweight="bold", pad=10)
        for idx, pct in enumerate(pcts):
            ax.text(pct + 1.2, idx, f"{pct:.1f}%", va="center", fontsize=8)
        fig.tight_layout()
        p3 = output_dir / "missing_values_summary.png"
        fig.savefig(p3)
        plt.close(fig)
        saved_files.append(p3.name)

    # 4. Description word length distribution by class
    if "cleaned_description" in df.columns and "label" in df.columns:
        word_lens = df["cleaned_description"].fillna("").astype(str).str.split().str.len()
        legit_lens = word_lens[df["label"] == 0].clip(upper=800)
        fraud_lens = word_lens[df["label"] == 1].clip(upper=800)
        fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=150)
        ax.hist(legit_lens, bins=40, alpha=0.65, density=True, label="Legitimate (0)", color="#22C55E")
        ax.hist(fraud_lens, bins=40, alpha=0.65, density=True, label="Fraudulent (1)", color="#EF4444")
        ax.set_xlabel("Cleaned Description Length (Words, clipped at 800)")
        ax.set_ylabel("Normalized Density")
        ax.set_title("Cleaned Description Word-Length Density by Class", fontweight="bold", pad=12)
        ax.legend()
        fig.tight_layout()
        p4 = output_dir / "description_length_distribution.png"
        fig.savefig(p4)
        plt.close(fig)
        saved_files.append(p4.name)

    return saved_files


def format_statistics_markdown(stats: dict[str, Any], charts: list[str]) -> str:
    """Render dataset statistics and chart inventory as Markdown."""
    lines = [
        "# ScamShield AI – Dataset Statistics Report (Phase 5)",
        "",
        "## Core Counts & Class Imbalance",
        "",
        f"- **Total cleaned records:** {stats['total_records']:,}",
        f"- **Legitimate (`0`):** {stats['legitimate_count']:,} ({stats['legitimate_pct']}%)",
        f"- **Fraudulent (`1`):** {stats['fraudulent_count']:,} ({stats['fraudulent_pct']}%)",
        f"- **Class imbalance ratio (Legitimate : Fraudulent):** {stats['class_imbalance_ratio_legit_to_fraud']} : 1",
        "",
        "## Opportunity Type Distribution (Job & Internship Only)",
        "",
        "| Opportunity Type | Legitimate (0) | Fraudulent (1) | Total |",
        "|---|---:|---:|---:|",
    ]
    for opp_type, counts in stats["opportunity_type_by_class"].items():
        lines.append(f"| {opp_type} | {counts['legitimate']:,} | {counts['fraudulent']:,} | {counts['total']:,} |")

    dup = stats["duplicate_summary"]
    lines.extend([
        "",
        "## Duplicate & Fingerprint Summary",
        "",
        f"- **Duplicate records removed during cleaning:** {dup['duplicate_records_removed_during_cleaning']:,}",
        f"- **Conflicting-label duplicates removed:** {dup['conflicting_label_duplicates_removed']:,}",
        f"- **Remaining duplicate `(title, description)` pairs:** {dup['remaining_duplicate_title_description_pairs']:,}",
        f"- **Unique `description_fingerprint` hashes:** {dup['unique_description_fingerprints']:,}",
        f"- **Shared descriptions across distinct titles:** {dup['shared_descriptions_across_distinct_titles']:,}",
        "",
        "## Dataset Source Distribution",
        "",
    ])
    for src, cnt in stats["source_distribution"].items():
        lines.append(f"- **{src}:** {cnt:,} records")

    lines.extend(["", "## Missing / Unavailable Values Summary", "", "| Column | Missing Count | Missing % |", "|---|---:|---:|"])
    for col, info in stats["missing_values_summary"].items():
        if info["missing_count"] > 0:
            lines.append(f"| `{col}` | {info['missing_count']:,} | {info['missing_pct']}% |")

    if charts:
        lines.extend(["", "## Generated Charts (`ml/reports/`)", ""])
        for chart in charts:
            lines.append(f"- `{chart}`")
    return "\n".join(lines) + "\n"


def run_statistics(
    dataset_path: Path = DEFAULT_PROCESSED_PATH,
    cleaning_report_path: Path = DEFAULT_CLEANING_REPORT_PATH,
    reports_dir: Path = REPORTS_DIR,
) -> dict[str, Any]:
    """Compute statistics, generate charts, and write JSON/Markdown reports."""
    df = pd.read_csv(dataset_path, keep_default_na=False)
    cleaning_report = json.loads(cleaning_report_path.read_text(encoding="utf-8")) if cleaning_report_path.exists() else None
    stats = compute_statistics(df, cleaning_report)
    charts = generate_charts(df, stats, reports_dir)
    stats["generated_charts"] = charts

    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "dataset_statistics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    (reports_dir / "dataset_statistics.md").write_text(format_statistics_markdown(stats, charts), encoding="utf-8")
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute ScamShield AI dataset statistics and charts.")
    parser.add_argument("--data", type=Path, default=DEFAULT_PROCESSED_PATH, help="Path to cleaned CSV.")
    parser.add_argument("--cleaning-report", type=Path, default=DEFAULT_CLEANING_REPORT_PATH, help="Cleaning audit JSON.")
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR, help="Directory for charts and reports.")
    args = parser.parse_args()
    stats = run_statistics(args.data, args.cleaning_report, args.reports_dir)
    print(json.dumps({
        "total_records": stats["total_records"],
        "legitimate_count": stats["legitimate_count"],
        "fraudulent_count": stats["fraudulent_count"],
        "generated_charts": stats["generated_charts"],
    }, indent=2))


if __name__ == "__main__":
    main()
