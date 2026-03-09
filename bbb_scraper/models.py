from dataclasses import dataclass, asdict
from typing import Optional, List

@dataclass
class City:
    name: str # e.g. "Chicago, IL"
    value: str # e.g. "chicago-il"

@dataclass
class Category:
    name: str
    value: str
    subcategories: Optional[List['Category']] = None

@dataclass
class SortingOption:
    name: str
    value: str

@dataclass
class Business:
    name: str
    rating: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    profile_url: Optional[str] = None
    category_tags: Optional[str] = None
    city_state: Optional[str] = None
    map: Optional[str] = None
    
    def to_dict(self):
        return asdict(self)
