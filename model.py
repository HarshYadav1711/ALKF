"""Data structures for site, buildings, and plaza."""

from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class Building:
    """Building with type, footprint dimensions, and position."""
    building_type: str  # "A" or "B"
    x: float  # bottom-left x coordinate
    y: float  # bottom-left y coordinate
    width: float
    height: float
    
    @property
    def area(self) -> float:
        """Footprint area."""
        return self.width * self.height
    
    def center(self) -> Tuple[float, float]:
        """Center point coordinates."""
        return (self.x + self.width / 2, self.y + self.height / 2)


@dataclass
class Site:
    """Site configuration."""
    width: float = 200.0
    height: float = 140.0


@dataclass
class Plaza:
    """Central plaza configuration."""
    size: float = 40.0
    
    def get_position(self, site: Site) -> Tuple[float, float]:
        """Bottom-left corner of plaza (centered in site)."""
        center_x = site.width / 2
        center_y = site.height / 2
        return (center_x - self.size / 2, center_y - self.size / 2)


@dataclass
class Layout:
    """Complete building layout."""
    buildings: List[Building]
    site: Site
    plaza: Plaza
    
    def get_counts(self) -> Tuple[int, int]:
        """Return (count_A, count_B)."""
        count_A = sum(1 for b in self.buildings if b.building_type == "A")
        count_B = sum(1 for b in self.buildings if b.building_type == "B")
        return (count_A, count_B)
    
    def total_area(self) -> float:
        """Total built area."""
        return sum(b.area for b in self.buildings)
