import argparse
from typing import List, Optional, Tuple, Dict

from bbb_scraper.config import SUPPORTED_FORMATS, DEFAULT_OUTPUT_FORMAT
from bbb_scraper.models import City, Category, SortingOption
from bbb_scraper.logger import logger

class CLIHandler:
    def __init__(self, cities: List[City], categories: List[Category], sorting_options: List[SortingOption]):
        self.cities = cities
        self.categories = categories
        self.sorting_options = sorting_options

        # Build category code mapping
        self.cat_mapping: Dict[str, Category] = {}
        for p_idx, parent in enumerate(self.categories, start=1):
            if parent.subcategories:
                for s_idx, sub in enumerate(parent.subcategories, start=1):
                    code = f"{p_idx}{s_idx}"
                    # Intentionally allowing overwrite if overlaps occur as per strict constraint
                    self.cat_mapping[code] = sub

    def get_user_selections(self) -> Tuple[City, Category, SortingOption, str]:
        """Parses CLI arguments, overriding with interactive prompts where arguments are missing."""
        parser = argparse.ArgumentParser(description="Professional BBB Web Scraper")
        parser.add_argument("-c", "--city", type=str, help="City name (e.g., 'Chicago')")
        parser.add_argument("-f", "--category", type=str, help="Business category name")
        parser.add_argument("-s", "--sort", type=str, help="Sorting method (e.g., 'recommended')")
        parser.add_argument("-o", "--output", type=str, choices=SUPPORTED_FORMATS, help="Output format (csv, json, xlsx)")
        args = parser.parse_args()

        city = self._resolve_city(args.city)
        category = self._resolve_category(args.category)
        sort = self._resolve_sort(args.sort)
        output_format = self._resolve_output(args.output)

        return city, category, sort, output_format

    def _display_grid(self, items: List[str], grid_cols: int = 3):
        """Displays a numbered list in a grid footprint down the columns."""
        import math
        items_with_idx = list(enumerate(items, start=1))
        num_rows = math.ceil(len(items) / grid_cols)
        
        for r in range(num_rows):
            row_str = ""
            for c in range(grid_cols):
                idx_in_list = c * num_rows + r
                if idx_in_list < len(items):
                    orig_idx, item = items_with_idx[idx_in_list]
                    row_str += f"{orig_idx:<2d}  {item:<25}"
            print(row_str)

    def _display_categories_grid(self):
        """Displays categories in a 3-column grid format."""
        print("\n" + "─" * 80)
        print("     Categories")
        print("─" * 80)
        print("  Format: <parent_number><sub_number>  e.g. '12' = Auto Services → Auto Glass Repair\n")
        
        # Group into rows of 3 columns
        num_cols = 3
        groups = [self.categories[i:i + num_cols] for i in range(0, len(self.categories), num_cols)]
        
        col_width = 35
        p_idx_base = 1

        for group in groups:
            # For this group, what is the max number of lines?
            # A line is either the parent title or a subcategory
            col_lines = []
            for j, parent in enumerate(group):
                lines = [f"  {p_idx_base + j}  {parent.name}"]
                if parent.subcategories:
                    for s_idx, sub in enumerate(parent.subcategories, start=1):
                        lines.append(f"       {s_idx}  {sub.name}")
                col_lines.append(lines)

            max_lines = max(len(c) for c in col_lines) if col_lines else 0

            for line_idx in range(max_lines):
                row_str = ""
                for col in col_lines:
                    if line_idx < len(col):
                        row_str += f"{col[line_idx]:<{col_width}}"
                    else:
                        row_str += " " * col_width
                print(row_str)
            print() # empty line between groups
            p_idx_base += len(group)


    def _prompt_selection(self, label: str, options: List[str] = None, default_idx: int = None, is_category: bool = False) -> str:
        """Prompts the user until a valid index or code is selected."""
        while True:
            try:
                if is_category:
                    selection = input(f"\nSelect {label} Code (e.g. '12'): ").strip()
                    if selection in self.cat_mapping:
                        return selection
                    print("Invalid Category Code. Please try again.")
                else:
                    msg = f"\nSelect {label} (Required)" if default_idx is None else f"\nSelect {label} [Default: {options[default_idx]}]: "
                    selection = input(msg)
                    if not selection and default_idx is not None:
                        return str(default_idx + 1)
                    
                    idx = int(selection) - 1
                    if 0 <= idx < len(options):
                        return str(idx + 1)
                    print(f"Invalid {label} number. Please select a number between 1 and {len(options)}.")
            except ValueError:
                print("Invalid input.")

    def _resolve_city(self, arg_city: Optional[str]) -> City:
        if arg_city:
            matched = next((c for c in self.cities if arg_city.lower() in c.name.lower()), None)
            if matched:
                return matched
            logger.warning(f"City '{arg_city}' not found. Falling back to interactive selection.")
        
        print("\n" + "─" * 80)
        print("    Cities")
        print("─" * 80)
        self._display_grid([c.name for c in self.cities], grid_cols=3)
        idx_str = self._prompt_selection("City", [c.name for c in self.cities])
        return self.cities[int(idx_str) - 1]

    def _resolve_category(self, arg_cat: Optional[str]) -> Category:
        if arg_cat:
            # Try matching subcategories explicitly
            for sub in self.cat_mapping.values():
                if arg_cat.lower() in sub.name.lower():
                    return sub
            logger.warning(f"Category '{arg_cat}' not found. Falling back to interactive selection.")

        self._display_categories_grid()
        code = self._prompt_selection("Category", is_category=True)
        return self.cat_mapping[code]

    def _resolve_sort(self, arg_sort: Optional[str]) -> SortingOption:
        if arg_sort:
            matched = next((s for s in self.sorting_options if arg_sort.lower() in s.value.lower() or arg_sort.lower() in s.name.lower()), None)
            if matched:
                return matched
            logger.warning(f"Sorting method '{arg_sort}' not found. Falling back to interactive selection.")

        print("\n" + "─" * 80)
        print("    Sorting Method")
        print("─" * 80)
        options = [s.name for s in self.sorting_options]
        for i, opt in enumerate(options, start=1):
            print(f"  {i}. {opt}")
            
        default_idx = next((i for i, s in enumerate(self.sorting_options) if s.value == "recommended"), 0)
        idx_str = self._prompt_selection("Sorting Method", options, default_idx=default_idx)
        return self.sorting_options[int(idx_str) - 1]

    def _resolve_output(self, arg_output: Optional[str]) -> str:
        if arg_output and arg_output.lower() in SUPPORTED_FORMATS:
            return arg_output.lower()

        print("\n" + "─" * 80)
        print("    Output Format")
        print("─" * 80)
        for i, fmt in enumerate(SUPPORTED_FORMATS, start=1):
            print(f"  {i}. {fmt.upper()}")
            
        default_idx = SUPPORTED_FORMATS.index(DEFAULT_OUTPUT_FORMAT)
        idx_str = self._prompt_selection("Output Format", SUPPORTED_FORMATS, default_idx=default_idx)
        return SUPPORTED_FORMATS[int(idx_str) - 1]
