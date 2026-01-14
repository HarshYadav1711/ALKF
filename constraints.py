"""Rule checking module for building layouts."""

from dataclasses import dataclass
from typing import List, Tuple, Dict
from model import Building, Site, Plaza
from geometry import (
    is_inside_site,
    building_to_rect,
    edge_to_edge_distance,
    distance_to_boundary,
    center_distance,
    rectangles_overlap
)


@dataclass
class RuleResult:
    """Result of checking a single rule."""
    passed: bool
    diagnostics: Dict


@dataclass
class LayoutEvaluation:
    """Complete evaluation of a layout against all rules."""
    rule1_inside_site: RuleResult
    rule2_building_separation: RuleResult
    rule3_boundary_distance: RuleResult
    rule4_neighbour_mix: RuleResult
    rule5_plaza_overlap: RuleResult
    
    def all_passed(self) -> bool:
        """Check if all rules passed."""
        return (self.rule1_inside_site.passed and
                self.rule2_building_separation.passed and
                self.rule3_boundary_distance.passed and
                self.rule4_neighbour_mix.passed and
                self.rule5_plaza_overlap.passed)


class RuleChecker:
    """Validates layouts against all assignment rules."""
    
    def __init__(self, site: Site, plaza: Plaza):
        self.site = site
        self.plaza = plaza
        self.min_building_separation = 15.0
        self.min_boundary_distance = 10.0
        self.neighbour_mix_distance = 60.0
    
    def evaluate_layout_constraints(self, buildings: List[Building]) -> LayoutEvaluation:
        """Evaluate layout against all assignment rules."""
        return LayoutEvaluation(
            rule1_inside_site=self._check_buildings_inside_site(buildings),
            rule2_building_separation=self._check_min_building_separation(buildings),
            rule3_boundary_distance=self._check_min_boundary_distance(buildings),
            rule4_neighbour_mix=self._check_neighbour_mix_rule(buildings),
            rule5_plaza_overlap=self._check_plaza_overlap(buildings)
        )
    
    def _check_buildings_inside_site(self, buildings: List[Building]) -> RuleResult:
        """Check all buildings are fully inside the 200m × 140m site."""
        violations = []
        for i, building in enumerate(buildings):
            if not is_inside_site(building, self.site):
                violations.append({
                    "building_index": i,
                    "building_type": building.building_type,
                    "position": (building.x, building.y),
                    "dimensions": (building.width, building.height)
                })
        
        passed = len(violations) == 0
        diagnostics = {
            "violations": violations,
            "total_buildings": len(buildings),
            "violating_buildings": len(violations)
        }
        
        return RuleResult(passed=passed, diagnostics=diagnostics)
    
    def _check_min_building_separation(self, buildings: List[Building]) -> RuleResult:
        """Check minimum 15m edge-to-edge distance between any two buildings."""
        violations = []
        min_distance = float('inf')
        
        for i in range(len(buildings)):
            for j in range(i + 1, len(buildings)):
                building_rect = building_to_rect(buildings[i])
                other_rect = building_to_rect(buildings[j])
                dist = edge_to_edge_distance(building_rect, other_rect)
                min_distance = min(min_distance, dist)
                
                if dist < self.min_building_separation:
                    violations.append({
                        "building_indices": (i, j),
                        "building_types": (buildings[i].building_type, buildings[j].building_type),
                        "distance": dist,
                        "required": self.min_building_separation,
                        "shortfall": self.min_building_separation - dist
                    })
        
        passed = len(violations) == 0
        diagnostics = {
            "violations": violations,
            "minimum_distance_found": min_distance if min_distance < float('inf') else None,
            "required_minimum": self.min_building_separation,
            "total_pairs": len(buildings) * (len(buildings) - 1) // 2 if len(buildings) > 1 else 0,
            "violating_pairs": len(violations)
        }
        
        return RuleResult(passed=passed, diagnostics=diagnostics)
    
    def _check_min_boundary_distance(self, buildings: List[Building]) -> RuleResult:
        """Check minimum 10m edge-to-edge distance from buildings to site boundary."""
        violations = []
        min_boundary_dist = float('inf')
        
        for i, building in enumerate(buildings):
            building_rect = building_to_rect(building)
            dist = distance_to_boundary(building_rect, self.site)
            min_boundary_dist = min(min_boundary_dist, dist)
            
            if dist < self.min_boundary_distance:
                violations.append({
                    "building_index": i,
                    "building_type": building.building_type,
                    "distance_to_boundary": dist,
                    "required": self.min_boundary_distance,
                    "shortfall": self.min_boundary_distance - dist
                })
        
        passed = len(violations) == 0
        diagnostics = {
            "violations": violations,
            "minimum_boundary_distance_found": min_boundary_dist if min_boundary_dist < float('inf') else None,
            "required_minimum": self.min_boundary_distance,
            "violating_buildings": len(violations)
        }
        
        return RuleResult(passed=passed, diagnostics=diagnostics)
    
    def _check_neighbour_mix_rule(self, buildings: List[Building]) -> RuleResult:
        """Check every Tower A has at least one Tower B within 60m (center-to-center)."""
        violations = []
        tower_A_buildings = [b for b in buildings if b.building_type == "A"]
        tower_B_buildings = [b for b in buildings if b.building_type == "B"]
        
        for i, building_A in enumerate(tower_A_buildings):
            min_distance_to_B = float('inf')
            nearest_B_index = None
            
            for j, building_B in enumerate(tower_B_buildings):
                dist = center_distance(building_A, building_B)
                if dist < min_distance_to_B:
                    min_distance_to_B = dist
                    nearest_B_index = j
            
            if min_distance_to_B > self.neighbour_mix_distance:
                building_A_index = buildings.index(building_A)
                violations.append({
                    "tower_A_index": building_A_index,
                    "tower_A_position": building_A.center(),
                    "nearest_tower_B_distance": min_distance_to_B,
                    "required_maximum": self.neighbour_mix_distance,
                    "excess": min_distance_to_B - self.neighbour_mix_distance
                })
        
        passed = len(violations) == 0
        diagnostics = {
            "violations": violations,
            "total_tower_A": len(tower_A_buildings),
            "total_tower_B": len(tower_B_buildings),
            "violating_tower_A": len(violations),
            "required_maximum_distance": self.neighbour_mix_distance
        }
        
        return RuleResult(passed=passed, diagnostics=diagnostics)
    
    def _check_plaza_overlap(self, buildings: List[Building]) -> RuleResult:
        """Check no building footprint overlaps the 40m × 40m central plaza."""
        plaza_x, plaza_y = self.plaza.get_position(self.site)
        plaza_rect = (plaza_x, plaza_y, self.plaza.size, self.plaza.size)
        
        violations = []
        
        for i, building in enumerate(buildings):
            building_rect = building_to_rect(building)
            if rectangles_overlap(building_rect, plaza_rect):
                violations.append({
                    "building_index": i,
                    "building_type": building.building_type,
                    "building_position": (building.x, building.y),
                    "plaza_position": (plaza_x, plaza_y),
                    "plaza_size": self.plaza.size
                })
        
        passed = len(violations) == 0
        diagnostics = {
            "violations": violations,
            "plaza_position": (plaza_x, plaza_y),
            "plaza_size": self.plaza.size,
            "violating_buildings": len(violations)
        }
        
        return RuleResult(passed=passed, diagnostics=diagnostics)
