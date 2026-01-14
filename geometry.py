"""Geometry utility functions for rectangles."""

from typing import Tuple
from model import Building, Site


def rectangles_overlap(rect1: Tuple[float, float, float, float],
                      rect2: Tuple[float, float, float, float]) -> bool:
    """Check if two rectangles overlap."""
    x1, y1, w1, h1 = rect1
    x2, y2, w2, h2 = rect2
    
    return not (x1 + w1 <= x2 or x2 + w2 <= x1 or
                y1 + h1 <= y2 or y2 + h2 <= y1)


def edge_to_edge_distance(building_rect: Tuple[float, float, float, float],
                          other_rect: Tuple[float, float, float, float]) -> float:
    """Minimum edge-to-edge distance between two rectangles."""
    x1, y1, w1, h1 = building_rect
    x2, y2, w2, h2 = other_rect
    
    if x1 + w1 <= x2:
        dx = x2 - (x1 + w1)
    elif x2 + w2 <= x1:
        dx = x1 - (x2 + w2)
    else:
        dx = 0
    
    if y1 + h1 <= y2:
        dy = y2 - (y1 + h1)
    elif y2 + h2 <= y1:
        dy = y1 - (y2 + h2)
    else:
        dy = 0
    
    return (dx**2 + dy**2)**0.5


def distance_to_boundary(building_rect: Tuple[float, float, float, float],
                         site: Site) -> float:
    """Minimum edge-to-edge distance from rectangle to site boundary."""
    x, y, width, height = building_rect
    
    return min(x, y, site.width - (x + width), site.height - (y + height))


def building_to_rect(building: Building) -> Tuple[float, float, float, float]:
    """Convert Building to (x, y, width, height) tuple."""
    return (building.x, building.y, building.width, building.height)


def center_distance(building1: Building, building2: Building) -> float:
    """Calculate center-to-center distance between two buildings."""
    c1 = building1.center()
    c2 = building2.center()
    return ((c1[0] - c2[0])**2 + (c1[1] - c2[1])**2)**0.5


def is_inside_site(building: Building, site: Site) -> bool:
    """Check if building is fully inside site."""
    return (building.x >= 0 and building.y >= 0 and
            building.x + building.width <= site.width and
            building.y + building.height <= site.height)
