import os
import json
import pandas as pd
from typing import List, Tuple

from datetime import datetime

from bbb_scraper.models import Business
from bbb_scraper.config import OUTPUT_DIR, SUPPORTED_FORMATS
from bbb_scraper.logger import logger

def export_data(businesses: List[Business], format_type: str, category_name: str, city_name: str) -> Tuple[str, int]:
    """Exports a list of Business objects to the specified format."""
    
    if not businesses:
        logger.warning("No businesses to export.")
        return "", 0
        
    format_type = format_type.lower()
    if format_type not in SUPPORTED_FORMATS:
        logger.error(f"Unsupported format: {format_type}. Defaulting to csv.")
        format_type = "csv"
        
    # Using pandas for all processing
    df = pd.DataFrame([b.to_dict() for b in businesses])
    
    # 1. Remove duplicate rows where all columns are identical
    df.drop_duplicates(inplace=True)
    
    # 2. Remove rows where phone column is empty or missing
    df['phone'] = df['phone'].replace("", pd.NA)
    df.dropna(subset=['phone'], inplace=True)
    
    if df.empty:
        logger.warning("No businesses left to export after cleaning duplicates and empty phones.")
        return "", 0
        
    # Directory constraint formatting
    date_str = datetime.now().strftime("%Y-%m-%d")
    folder_path = os.path.join(OUTPUT_DIR, date_str)
    os.makedirs(folder_path, exist_ok=True)
    
    cat_clean = category_name.replace(" ", "-").replace("/", "-")
    city_clean = city_name.replace(" ", "-").replace(",", "")
    filename = f"{cat_clean}_{city_clean}.{format_type}"
    filepath = os.path.join(folder_path, filename)
    
    try:
        if format_type == "json":
            df.to_json(filepath, orient="records", force_ascii=False, indent=4)
        elif format_type == "csv":
            df.to_csv(filepath, index=False, encoding='utf-8')
        elif format_type == "xlsx":
            df.to_excel(filepath, index=False)
            
        logger.info(f"Successfully exported data to {filepath}")
        return filepath, len(df)
        
    except Exception as e:
        logger.error(f"Failed to export data to {format_type}: {e}")
        return "", 0
