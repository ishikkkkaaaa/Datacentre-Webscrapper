"""Exporter module for the Global Datacenter Web Scraper.

Handles deduplication, column sorting, and exporting results to CSV and styled Excel sheets.
"""

import logging
import pandas as pd
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

logger = logging.getLogger("exporter")


def deduplicate_records(records):
    """Deduplicates a list of datacenter dictionaries.

    Groups records by normalized (Name + Country) and merges details
    to preserve contact details (phone/email) and other fields across duplicates.
    """
    if not records:
        return pd.DataFrame(columns=["Name", "City", "Country", "Phone", "Email", "Website", "Provider"])

    # Convert raw dictionary records to a pandas DataFrame
    df = pd.DataFrame(records)

    # Standardize columns and fill NaNs with empty string
    for col in ["Name", "City", "Country", "Phone", "Email", "Website", "Provider"]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("").astype(str).str.strip()

    # Create temporary deduplication key (Name + Country, lowercased)
    df["_dedup_key"] = df["Name"].str.lower() + "||" + df["Country"].str.lower()

    # Smart group merge: group by the dedup key and select the best values
    clean_rows = []
    grouped = df.groupby("_dedup_key")
    
    for _, group in grouped:
        # Sort group rows so that rows with more non-empty columns rise to the top
        # Specifically prioritize rows having Phone or Email or Website
        score = (group["Phone"].ne("").astype(int) + 
                 group["Email"].ne("").astype(int) * 1.5 + 
                 group["Website"].ne("").astype(int) * 0.5)
        
        best_row_idx = score.idxmax()
        base_record = group.loc[best_row_idx].to_dict()

        # For empty fields in base record, attempt to fill from other rows in this group
        for col in ["City", "Phone", "Email", "Website", "Provider"]:
            if not base_record[col]:
                # Find first non-empty value in the group
                non_empty = group[group[col].ne("")][col]
                if not non_empty.empty:
                    base_record[col] = non_empty.iloc[0]
                    
        clean_rows.append(base_record)

    df_clean = pd.DataFrame(clean_rows)
    
    # Drop temporary key
    df_clean = df_clean.drop(columns=["_dedup_key", "detail_url"], errors="ignore")
    
    # Reorder columns to standard format
    column_order = ["Name", "City", "Country", "Phone", "Email", "Website", "Provider"]
    df_clean = df_clean.reindex(columns=column_order)
    
    # Final sort by Country and Name
    df_clean = df_clean.sort_values(by=["Country", "City", "Name"]).reset_index(drop=True)
    return df_clean


def export_data(df, format_choice, csv_path, excel_path):
    """Exports the cleaned DataFrame to CSV, Excel, or both formats."""
    if format_choice in ["csv", "both"]:
        logger.info(f"Exporting to CSV: {csv_path}")
        df.to_csv(csv_path, index=False, encoding="utf-8")
        logger.info("CSV Export successful.")

    if format_choice in ["excel", "both"]:
        logger.info(f"Exporting to Styled Excel: {excel_path}")
        
        # Write to Excel using openpyxl engine
        with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Datacenters", index=False)
            
            # Format spreadsheet styling
            workbook = writer.book
            worksheet = writer.sheets["Datacenters"]
            
            # Freeze the top (header) row
            worksheet.freeze_panes = "A2"
            
            # Make header cells bold
            header_font = Font(name="Calibri", size=11, bold=True)
            for col_num in range(1, len(df.columns) + 1):
                cell = worksheet.cell(row=1, column=col_num)
                cell.font = header_font

            # Automatically adjust column widths based on maximum string lengths
            for col in worksheet.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    val_str = str(cell.value or "")
                    if len(val_str) > max_len:
                        max_len = len(val_str)
                # Set dynamic column width with buffer padding
                worksheet.column_dimensions[col_letter].width = max(max_len + 3, 11)

        logger.info("Excel Export successful.")
