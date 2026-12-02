"""Professional blue-and-white PDF report generator for Q-DruGenius (Phase 4).

Generates multi-page scientific PDF reports for:
1. Single-molecule ADMET predictions (2D structure, descriptors, all 22 endpoints,
   Classical vs. Hybrid comparison, methodology, and disclaimer).
2. Batch ADMET screening summaries (summary counts, invalid rows, compact table,
   and disclaimer).

Uses Matplotlib's Agg backend and PdfPages so reports render identically on CPU
without external browser/native PDF dependencies.
"""

from datetime import datetime
from io import BytesIO
import textwrap
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

from config.settings import APP_SUBTITLE, APP_TITLE, PROJECT_STATS
from utils.batch_prediction import BatchPredictionResult
from utils.chemistry import MoleculeValidationResult
from utils.prediction import ADMETPredictionBundle

SCIENTIFIC_DISCLAIMER = (
    "These predictions are computational research estimates and are not a "
    "substitute for experimental validation or professional medical advice."
)

# Palette matching Q-DruGenius UI
NAVY = "#1E3A8A"
BLUE = "#1D4ED8"
CYAN = "#0891B2"
SOFT_BLUE = "#EFF6FF"
SOFT_CYAN = "#ECFEFF"
BORDER_BLUE = "#BFDBFE"
SLATE_DARK = "#0F172A"
SLATE_MUTED = "#475569"
ROW_ALT = "#F8FAFC"
WHITE = "#FFFFFF"


class ReportGenerationError(Exception):
    """User-safe error raised when PDF generation cannot be completed."""


def _new_a4_figure() -> Figure:
    """Create a clean A4 portrait Figure (inches) with full-page normalized axes."""
    return Figure(figsize=(8.27, 11.69), dpi=150, facecolor=WHITE)


def _draw_header_banner(fig: Figure, title: str, subtitle: str, timestamp: str) -> None:
    """Draw the top blue header banner across the A4 page."""
    ax = fig.add_axes([0.04, 0.895, 0.92, 0.082])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rect = FancyBboxPatch(
        (0, 0),
        1,
        1,
        boxstyle="round,pad=0.01,rounding_size=0.03",
        facecolor=NAVY,
        edgecolor=BLUE,
        linewidth=1.2,
    )
    ax.add_patch(rect)
    ax.text(
        0.025,
        0.64,
        title,
        color=WHITE,
        fontsize=15,
        fontweight="bold",
        va="center",
    )
    ax.text(
        0.025,
        0.26,
        subtitle,
        color="#DBEAFE",
        fontsize=8.8,
        va="center",
    )
    ax.text(
        0.975,
        0.26,
        f"Generated: {timestamp}",
        color="#E0F2FE",
        fontsize=8.2,
        ha="right",
        va="center",
    )


def _draw_footer(fig: Figure, page_num: int, total_pages: int) -> None:
    """Draw page footer with disclaimer reminder and page numbers."""
    fig.text(
        0.04,
        0.022,
        "Q-DruGenius Computational Research Report — Experimental validation required.",
        fontsize=7.5,
        color=SLATE_MUTED,
    )
    fig.text(
        0.96,
        0.022,
        f"Page {page_num} of {total_pages}",
        fontsize=7.5,
        color=SLATE_MUTED,
        ha="right",
    )


def _draw_disclaimer_box(fig: Figure, y_bottom: float = 0.048, height: float = 0.055) -> None:
    """Draw a bordered scientific disclaimer box."""
    ax = fig.add_axes([0.04, y_bottom, 0.92, height])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box = FancyBboxPatch(
        (0, 0),
        1,
        1,
        boxstyle="round,pad=0.008,rounding_size=0.02",
        facecolor=SOFT_CYAN,
        edgecolor=CYAN,
        linewidth=1.0,
    )
    ax.add_patch(box)
    wrapped = textwrap.fill(f"Scientific Disclaimer: {SCIENTIFIC_DISCLAIMER}", width=108)
    ax.text(0.018, 0.5, wrapped, fontsize=7.8, color="#164E63", va="center", fontweight="normal")


def _style_table(
    ax,
    col_labels: List[str],
    rows: List[List[str]],
    col_widths: Optional[List[float]] = None,
    font_size: float = 7.4,
    header_color: str = BLUE,
) -> None:
    """Render a clean blue-and-white table filling the given axes."""
    ax.axis("off")
    table = ax.table(
        cellText=rows,
        colLabels=col_labels,
        colWidths=col_widths,
        loc="upper center",
        cellLoc="left",
        colLoc="left",
        bbox=[0.0, 0.0, 1.0, 1.0],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(font_size)

    for (r_idx, _c_idx), cell in table.get_celld().items():
        cell.set_edgecolor(BORDER_BLUE)
        cell.set_linewidth(0.55)
        if r_idx == 0:
            cell.set_facecolor(header_color)
            cell.set_text_props(color=WHITE, fontweight="bold")
        else:
            cell.set_facecolor(WHITE if r_idx % 2 == 1 else ROW_ALT)
            cell.set_text_props(color=SLATE_DARK)


def _wrap_text(text: str, width: int) -> str:
    if not text:
        return ""
    return "\n".join(textwrap.wrap(str(text), width=width, break_long_words=True, break_on_hyphens=False))


def _truncate(text: str, max_len: int) -> str:
    s = str(text or "")
    return s if len(s) <= max_len else s[: max_len - 3] + "..."


def generate_single_molecule_pdf(
    validation: MoleculeValidationResult,
    prediction: ADMETPredictionBundle,
    molecule_name: Optional[str] = None,
    generated_at: Optional[datetime] = None,
) -> bytes:
    """Generate a two-page scientific PDF report for a single validated molecule."""
    if validation is None or not validation.is_valid:
        raise ReportGenerationError(
            "Valid molecule validation data is required to generate a PDF report."
        )
    if prediction is None or not prediction.success:
        raise ReportGenerationError(
            "Completed ADMET prediction results are required before generating a PDF report."
        )
    if len(prediction.classification_results) != 13 or len(prediction.regression_results) != 9:
        raise ReportGenerationError(
            "Incomplete ADMET endpoint results: expected 13 classification and 9 regression tasks."
        )

    ts = (generated_at or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    display_name = (molecule_name or validation.molecule_name or "").strip() or "Not provided"
    raw_smiles = validation.raw_smiles or prediction.canonical_smiles or ""
    canon_smiles = validation.canonical_smiles or prediction.canonical_smiles or ""

    try:
        pdf_buffer = BytesIO()
        with PdfPages(pdf_buffer) as pdf:
            # ======================== PAGE 1 ========================
            fig1 = _new_a4_figure()
            _draw_header_banner(
                fig1,
                f"{APP_TITLE} — Single-Molecule ADMET Report",
                f"{APP_SUBTITLE} | Computational Research Summary",
                ts,
            )

            # Project & Methodology Box
            ax_meth = fig1.add_axes([0.04, 0.775, 0.92, 0.105])
            ax_meth.set_xlim(0, 1)
            ax_meth.set_ylim(0, 1)
            ax_meth.axis("off")
            ax_meth.add_patch(
                FancyBboxPatch(
                    (0, 0),
                    1,
                    1,
                    boxstyle="round,pad=0.008,rounding_size=0.02",
                    facecolor=SOFT_BLUE,
                    edgecolor=BORDER_BLUE,
                    linewidth=0.9,
                )
            )
            ax_meth.text(
                0.015,
                0.82,
                "Project & Methodology Overview",
                fontsize=9.5,
                fontweight="bold",
                color=NAVY,
            )
            meth_text = (
                f"Q-DruGenius evaluates {PROJECT_STATS['admet_tasks']} ADMET endpoints "
                f"({PROJECT_STATS['classification_tasks']} classification, {PROJECT_STATS['regression_tasks']} regression) "
                "using two trained PyTorch architectures: (1) ClassicalADMET (2056 -> 512 -> 256 -> 128 -> 22) and "
                "(2) HybridQuantumADMET combining a classical branch with an 8-qubit, 2-layer PennyLane variational "
                "quantum circuit (RY AngleEmbedding, trainable Rot gates, ring CNOT, Pauli-Z measurements). "
                "Features: 2048-bit Morgan fingerprint (radius 2) + 8 ordered RDKit descriptors (scaled via "
                "StandardScaler and MinMaxScaler [0, pi] for the quantum branch)."
            )
            ax_meth.text(
                0.015,
                0.42,
                textwrap.fill(meth_text, width=116),
                fontsize=7.6,
                color=SLATE_DARK,
                va="center",
            )

            # Section 2: Molecule Summary (Left) + 2D Structure Image (Right)
            fig1.text(0.04, 0.745, "1. Molecule Identification & 2D Structure", fontsize=10.5, fontweight="bold", color=NAVY)

            ax_id = fig1.add_axes([0.04, 0.485, 0.52, 0.245])
            id_rows = [
                ["Molecule Name", _truncate(display_name, 42)],
                ["Input SMILES", _wrap_text(raw_smiles, 42)],
                ["Canonical SMILES", _wrap_text(canon_smiles, 42)],
                ["Molecular Formula", str(validation.formula or "N/A")],
                ["Molecular Weight", f"{validation.molecular_weight} g/mol"],
                ["Exact Mass", f"{validation.exact_mass} Da"],
                ["InChIKey", str(validation.inchi_key or "N/A")],
                ["Formal Charge / Rings", f"{validation.formal_charge} / {validation.ring_count} rings"],
            ]
            _style_table(
                ax_id,
                col_labels=["Property", "Value"],
                rows=id_rows,
                col_widths=[0.36, 0.64],
                font_size=7.4,
            )

            ax_img = fig1.add_axes([0.585, 0.485, 0.375, 0.245])
            ax_img.set_xticks([])
            ax_img.set_yticks([])
            for spine in ax_img.spines.values():
                spine.set_edgecolor(BORDER_BLUE)
                spine.set_linewidth(1.0)
            if validation.image is not None:
                ax_img.imshow(np.asarray(validation.image))
                ax_img.set_title("RDKit 2D Structure", fontsize=8.5, fontweight="bold", color=NAVY, pad=4)
            else:
                ax_img.text(0.5, 0.5, "2D Image Unavailable", ha="center", va="center", fontsize=8.5, color=SLATE_MUTED)

            # Section 3: Molecular Descriptors Table
            fig1.text(0.04, 0.448, "2. Molecular Descriptors (RDKit)", fontsize=10.5, fontweight="bold", color=NAVY)
            fig1.text(
                0.04,
                0.431,
                "Includes the 8 ordered training descriptors used as model inputs plus RDKit physicochemical summary values.",
                fontsize=7.7,
                color=SLATE_MUTED,
            )

            desc_dict = prediction.descriptor_dict
            desc_rows = [
                ["MolWt (Training #1)", f"{desc_dict.get('MolWt', 0.0):.3f}", "g/mol", "Molecular Weight"],
                ["LogP (Training #2)", f"{desc_dict.get('LogP', 0.0):.3f}", "RDKit Crippen", "Wildman-Crippen LogP"],
                ["TPSA (Training #3)", f"{desc_dict.get('TPSA', 0.0):.2f}", "A^2", "Topological Polar Surface Area"],
                ["HBD (Training #4)", f"{int(round(desc_dict.get('HBD', 0.0)))}", "Count", "Hydrogen Bond Donors"],
                ["HBA (Training #5)", f"{int(round(desc_dict.get('HBA', 0.0)))}", "Count", "Hydrogen Bond Acceptors"],
                ["RotatableBonds (Training #6)", f"{int(round(desc_dict.get('RotatableBonds', 0.0)))}", "Count", "Rotatable Bonds"],
                ["RingCount (Training #7)", f"{int(round(desc_dict.get('RingCount', 0.0)))}", "Count", "Total Rings"],
                ["FractionCSP3 (Training #8)", f"{desc_dict.get('FractionCSP3', 0.0):.4f}", "Ratio (0-1)", "Fraction of sp3 Carbons"],
                ["QED (RDKit Summary)", f"{validation.qed}", "Score (0-1)", "Quantitative Estimate of Drug-likeness"],
                ["Heavy / Total Atoms", f"{validation.heavy_atom_count} / {validation.total_atom_count}", "Count", "Heavy atoms / All atoms incl. H"],
            ]
            ax_desc = fig1.add_axes([0.04, 0.125, 0.92, 0.295])
            _style_table(
                ax_desc,
                col_labels=["Descriptor", "Value", "Unit / Scale", "Description"],
                rows=desc_rows,
                col_widths=[0.27, 0.14, 0.16, 0.43],
                font_size=7.6,
            )

            _draw_disclaimer_box(fig1, y_bottom=0.048, height=0.055)
            _draw_footer(fig1, 1, 2)
            pdf.savefig(fig1)

            # ======================== PAGE 2 ========================
            fig2 = _new_a4_figure()
            _draw_header_banner(
                fig2,
                f"{APP_TITLE} — 22 ADMET Predictions & Model Comparison",
                f"Molecule: {_truncate(display_name, 45)} | Canonical SMILES: {_truncate(canon_smiles, 48)}",
                ts,
            )

            # Section 4: 13 Classification Predictions
            fig2.text(
                0.04,
                0.865,
                "3. Classification Endpoints (13 Tasks — Sigmoid Probability, Threshold 0.50)",
                fontsize=10.2,
                fontweight="bold",
                color=NAVY,
            )
            cls_rows: List[List[str]] = []
            agree_count = 0
            abs_prob_diffs: List[float] = []
            for r in prediction.classification_results:
                c_prob = float(r["Classical Probability"])
                h_prob = float(r["Hybrid Probability"])
                delta = h_prob - c_prob
                abs_prob_diffs.append(abs(delta))
                same_cls = r["Classical Prediction"] == r["Hybrid Prediction"]
                if same_cls:
                    agree_count += 1
                cls_rows.append(
                    [
                        str(int(r["Index"]) + 1),
                        str(r["Endpoint"]),
                        str(r["ADMET Pillar"]),
                        f"{r['Classical Prediction']} ({c_prob:.4f})",
                        f"{r['Hybrid Prediction']} ({h_prob:.4f})",
                        f"{delta:+.4f}",
                    ]
                )

            ax_cls = fig2.add_axes([0.04, 0.495, 0.92, 0.358])
            _style_table(
                ax_cls,
                col_labels=["#", "Classification Endpoint", "Pillar", "Classical (Prob.)", "Hybrid (Prob.)", "Δ Prob (H-C)"],
                rows=cls_rows,
                col_widths=[0.04, 0.29, 0.12, 0.22, 0.22, 0.11],
                font_size=7.0,
            )

            # Section 5: 9 Regression Predictions
            fig2.text(
                0.04,
                0.466,
                "4. Regression Endpoints (9 Tasks — Original Unscaled TDC Target Scale)",
                fontsize=10.2,
                fontweight="bold",
                color=NAVY,
            )
            reg_rows: List[List[str]] = []
            for r in prediction.regression_results:
                c_val = float(r["Classical Prediction"])
                h_val = float(r["Hybrid Prediction"])
                reg_rows.append(
                    [
                        str(int(r["Index"]) + 1),
                        str(r["Endpoint"]),
                        str(r["ADMET Pillar"]),
                        f"{c_val:.4f}",
                        f"{h_val:.4f}",
                        f"{(h_val - c_val):+.4f}",
                        str(r["Unit / Scale"]),
                    ]
                )

            ax_reg = fig2.add_axes([0.04, 0.215, 0.92, 0.24])
            _style_table(
                ax_reg,
                col_labels=["#", "Regression Endpoint", "Pillar", "Classical", "Hybrid", "Δ (H-C)", "Verified Scale"],
                rows=reg_rows,
                col_widths=[0.04, 0.26, 0.12, 0.12, 0.12, 0.12, 0.22],
                font_size=7.1,
            )

            # Section 6: Classical vs Hybrid Comparison Summary Box
            ax_cmp = fig2.add_axes([0.04, 0.118, 0.92, 0.08])
            ax_cmp.set_xlim(0, 1)
            ax_cmp.set_ylim(0, 1)
            ax_cmp.axis("off")
            ax_cmp.add_patch(
                FancyBboxPatch(
                    (0, 0),
                    1,
                    1,
                    boxstyle="round,pad=0.008,rounding_size=0.02",
                    facecolor=SOFT_BLUE,
                    edgecolor=BORDER_BLUE,
                    linewidth=0.9,
                )
            )
            mean_abs_delta = float(np.mean(abs_prob_diffs)) if abs_prob_diffs else 0.0
            ax_cmp.text(
                0.015,
                0.76,
                "5. Classical vs. Hybrid Comparison Summary (Single Molecule)",
                fontsize=9.2,
                fontweight="bold",
                color=NAVY,
            )
            cmp_text = (
                f"Classification label agreement: {agree_count}/13 endpoints | "
                f"Mean absolute probability difference |Hybrid - Classical|: {mean_abs_delta:.4f}. "
                "Output probabilities reflect raw sigmoid(logit) scores at threshold 0.50, not calibrated confidence."
            )
            ax_cmp.text(
                0.015,
                0.34,
                textwrap.fill(cmp_text, width=116),
                fontsize=7.6,
                color=SLATE_DARK,
                va="center",
            )

            _draw_disclaimer_box(fig2, y_bottom=0.048, height=0.055)
            _draw_footer(fig2, 2, 2)
            pdf.savefig(fig2)

        pdf_bytes = pdf_buffer.getvalue()
        if not pdf_bytes.startswith(b"%PDF"):
            raise ReportGenerationError("Generated output did not produce a valid PDF header.")
        return pdf_bytes
    except ReportGenerationError:
        raise
    except Exception as exc:
        raise ReportGenerationError("Unable to generate the single-molecule PDF report.") from exc


def generate_batch_summary_pdf(
    batch_result: BatchPredictionResult,
    source_filename: Optional[str] = None,
    generated_at: Optional[datetime] = None,
) -> bytes:
    """Generate a professional PDF summary report for batch ADMET prediction results."""
    if batch_result is None or not batch_result.success:
        raise ReportGenerationError(
            "Valid completed batch prediction results are required to generate a PDF summary."
        )
    if batch_result.combined_df is None or batch_result.combined_df.empty:
        raise ReportGenerationError("Batch prediction results table is empty.")

    ts = (generated_at or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    fname = (source_filename or "").strip() or "Uploaded CSV"

    # Build compact per-molecule summary rows from real batch outputs
    compact_rows: List[List[str]] = []
    cls_prob_cols_c = [c for c in batch_result.combined_df.columns if c.endswith("__Classical_Class")]
    cls_prob_cols_h = [c for c in batch_result.combined_df.columns if c.endswith("__Hybrid_Class")]

    for _, row in batch_result.combined_df.iterrows():
        row_num = str(row.get("Row", ""))
        ident = str(row.get("Identifier", "")).strip()
        smi = str(row.get("Input_SMILES", "")).strip()
        mol_label = f"{ident} ({_truncate(smi, 22)})" if ident else _truncate(smi, 28)
        status = str(row.get("Status", ""))

        if status != "Valid":
            compact_rows.append([row_num, mol_label, "Invalid", "—", "—", "—", "—"])
        else:
            c_pos = sum(1 for col in cls_prob_cols_c if row.get(col) == "Positive (1)")
            h_pos = sum(1 for col in cls_prob_cols_h if row.get(col) == "Positive (1)")
            ames_c = row.get("ames__Classical_Prob")
            ames_h = row.get("ames__Hybrid_Prob")
            herg_c = row.get("herg__Classical_Prob")
            herg_h = row.get("herg__Hybrid_Prob")
            sol_c = row.get("solubility_aqsoldb__Classical_Pred")
            sol_h = row.get("solubility_aqsoldb__Hybrid_Pred")

            compact_rows.append(
                [
                    row_num,
                    mol_label,
                    "Valid",
                    f"{c_pos}/13 | {h_pos}/13",
                    f"{ames_c:.2f} | {ames_h:.2f}" if pd.notna(ames_c) and pd.notna(ames_h) else "—",
                    f"{herg_c:.2f} | {herg_h:.2f}" if pd.notna(herg_c) and pd.notna(herg_h) else "—",
                    f"{sol_c:.2f} | {sol_h:.2f}" if pd.notna(sol_c) and pd.notna(sol_h) else "—",
                ]
            )

    rows_per_page_first = 18
    rows_per_page_cont = 28
    first_chunk = compact_rows[:rows_per_page_first]
    rest = compact_rows[rows_per_page_first:]
    extra_chunks = [rest[i : i + rows_per_page_cont] for i in range(0, len(rest), rows_per_page_cont)]
    total_pages = 1 + len(extra_chunks)

    try:
        pdf_buffer = BytesIO()
        with PdfPages(pdf_buffer) as pdf:
            # ======================== PAGE 1 ========================
            fig1 = _new_a4_figure()
            _draw_header_banner(
                fig1,
                f"{APP_TITLE} — Batch ADMET Summary Report",
                f"Input Source: {_truncate(fname, 52)} | 22 Endpoints (Classical & Hybrid)",
                ts,
            )

            fig1.text(0.04, 0.865, "1. Batch Processing Summary", fontsize=10.5, fontweight="bold", color=NAVY)
            ax_sum = fig1.add_axes([0.04, 0.77, 0.92, 0.082])
            _style_table(
                ax_sum,
                col_labels=["Total Molecules", "Successful Predictions", "Invalid SMILES", "Processing Status"],
                rows=[
                    [
                        str(batch_result.total_molecules),
                        str(batch_result.valid_molecules),
                        str(batch_result.invalid_molecules),
                        batch_result.processing_status,
                    ]
                ],
                col_widths=[0.22, 0.24, 0.22, 0.32],
                font_size=8.5,
            )

            # Invalid molecules section (compact, up to 6 rows on page 1)
            table_top = 0.735
            if batch_result.invalid_molecules > 0 and not batch_result.invalid_df.empty:
                fig1.text(
                    0.04,
                    0.738,
                    f"2. Invalid Molecules Summary ({batch_result.invalid_molecules} total)",
                    fontsize=10.0,
                    fontweight="bold",
                    color=NAVY,
                )
                inv_rows = [
                    [
                        str(r["Row"]),
                        _truncate(str(r["Input_SMILES"]), 34) or "(empty)",
                        _truncate(str(r["Error_Reason"]), 60),
                    ]
                    for _, r in batch_result.invalid_df.head(6).iterrows()
                ]
                if len(batch_result.invalid_df) > 6:
                    inv_rows.append(["...", f"+{len(batch_result.invalid_df) - 6} more", "See downloaded CSV for full list"])
                ax_inv = fig1.add_axes([0.04, 0.585, 0.92, 0.14])
                _style_table(
                    ax_inv,
                    col_labels=["Row", "Input SMILES", "Error Reason"],
                    rows=inv_rows,
                    col_widths=[0.08, 0.34, 0.58],
                    font_size=7.2,
                )
                table_top = 0.555

            fig1.text(
                0.04,
                table_top,
                "Compact Results Overview (C = Classical, H = Hybrid; full 22 endpoints in CSV exports)",
                fontsize=9.8,
                fontweight="bold",
                color=NAVY,
            )
            table_bottom = 0.125
            ax_tbl1 = fig1.add_axes([0.04, table_bottom, 0.92, table_top - table_bottom - 0.018])
            _style_table(
                ax_tbl1,
                col_labels=[
                    "Row",
                    "Molecule / SMILES",
                    "Status",
                    "Cls Pos (C|H)",
                    "AMES Prob (C|H)",
                    "hERG Prob (C|H)",
                    "Solubility (C|H)",
                ],
                rows=first_chunk,
                col_widths=[0.06, 0.28, 0.09, 0.13, 0.14, 0.14, 0.16],
                font_size=7.0,
            )

            _draw_disclaimer_box(fig1, y_bottom=0.048, height=0.055)
            _draw_footer(fig1, 1, total_pages)
            pdf.savefig(fig1)

            # ======================== CONTINUATION PAGES ========================
            for p_offset, chunk in enumerate(extra_chunks, start=2):
                fig_c = _new_a4_figure()
                _draw_header_banner(
                    fig_c,
                    f"{APP_TITLE} — Batch ADMET Summary (Continued)",
                    f"Input Source: {_truncate(fname, 52)}",
                    ts,
                )
                ax_tbl = fig_c.add_axes([0.04, 0.125, 0.92, 0.74])
                _style_table(
                    ax_tbl,
                    col_labels=[
                        "Row",
                        "Molecule / SMILES",
                        "Status",
                        "Cls Pos (C|H)",
                        "AMES Prob (C|H)",
                        "hERG Prob (C|H)",
                        "Solubility (C|H)",
                    ],
                    rows=chunk,
                    col_widths=[0.06, 0.28, 0.09, 0.13, 0.14, 0.14, 0.16],
                    font_size=7.0,
                )
                _draw_disclaimer_box(fig_c, y_bottom=0.048, height=0.055)
                _draw_footer(fig_c, p_offset, total_pages)
                pdf.savefig(fig_c)

        pdf_bytes = pdf_buffer.getvalue()
        if not pdf_bytes.startswith(b"%PDF"):
            raise ReportGenerationError("Generated output did not produce a valid PDF header.")
        return pdf_bytes
    except ReportGenerationError:
        raise
    except Exception as exc:
        raise ReportGenerationError("Unable to generate the batch summary PDF report.") from exc
