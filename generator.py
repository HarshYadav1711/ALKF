"""Layout generation using randomized search with scoring."""

import random
from typing import List, Tuple
from dataclasses import dataclass
from model import Building, Site, Plaza, Layout
from constraints import RuleChecker, LayoutEvaluation


@dataclass
class ScoredLayout:
    """Layout with its evaluation and score."""
    layout: Layout
    evaluation: LayoutEvaluation
    score: float
    num_buildings: int
    total_area: float


class RandomizedSearchGenerator:
    """Generates layouts using randomized search with scoring."""
    
    def __init__(self, site: Site, plaza: Plaza, seed: int = None):
        self.site = site
        self.plaza = plaza
        self.checker = RuleChecker(site, plaza)
        self.tower_A_size = (30.0, 20.0)  # (width, height)
        self.tower_B_size = (20.0, 20.0)
        self.min_boundary = 10.0
        
        if seed is not None:
            random.seed(seed)
    
    def generate_candidates(self, num_candidates: int, max_buildings: int = 20) -> List[ScoredLayout]:
        """Generate candidate layouts using randomized search."""
        candidates = []
        
        for _ in range(num_candidates):
            layout = self._generate_random_layout(max_buildings)
            evaluation = self.checker.evaluate_layout_constraints(layout.buildings)
            score = self._compute_layout_score(layout, evaluation)
            
            candidates.append(ScoredLayout(
                layout=layout,
                evaluation=evaluation,
                score=score,
                num_buildings=len(layout.buildings),
                total_area=layout.total_area()
            ))
        
        candidates.sort(key=lambda x: x.score, reverse=True)
        return candidates
    
    def _generate_random_layout(self, max_buildings: int) -> Layout:
        """Generate a single random layout by attempting building placements."""
        buildings = []
        attempts_per_building = 100
        
        for _ in range(max_buildings):
            building_type = random.choice(["A", "B"])
            building = self._attempt_random_placement(building_type, buildings, attempts_per_building)
            if building is not None:
                buildings.append(building)
            else:
                break
        
        return Layout(buildings=buildings, site=self.site, plaza=self.plaza)
    
    def _attempt_random_placement(self, building_type: str, existing: List[Building], 
                                  max_attempts: int) -> Building:
        """Attempt to place a building at a random valid position."""
        width, height = self.tower_A_size if building_type == "A" else self.tower_B_size
        
        x_min = self.min_boundary
        y_min = self.min_boundary
        x_max = self.site.width - width - self.min_boundary
        y_max = self.site.height - height - self.min_boundary
        
        if x_max < x_min or y_max < y_min:
            return None
        
        for _ in range(max_attempts):
            x = random.uniform(x_min, x_max)
            y = random.uniform(y_min, y_max)
            
            building = Building(building_type, x, y, width, height)
            
            if self._is_placement_valid(building, existing):
                return building
        
        return None
    
    def _is_placement_valid(self, building: Building, existing: List[Building]) -> bool:
        """Quick validity check for a building placement."""
        from geometry import (is_inside_site, building_to_rect, edge_to_edge_distance, 
                             rectangles_overlap, distance_to_boundary)
        
        if not is_inside_site(building, self.site):
            return False
        
        building_rect = building_to_rect(building)
        if distance_to_boundary(building_rect, self.site) < self.min_boundary:
            return False
        
        plaza_x, plaza_y = self.plaza.get_position(self.site)
        plaza_rect = (plaza_x, plaza_y, self.plaza.size, self.plaza.size)
        if rectangles_overlap(building_rect, plaza_rect):
            return False
        
        for existing_building in existing:
            existing_rect = building_to_rect(existing_building)
            dist = edge_to_edge_distance(building_rect, existing_rect)
            if dist < self.checker.min_building_separation:
                return False
        
        return True
    
    def _compute_layout_score(self, layout: Layout, evaluation: LayoutEvaluation) -> float:
        """Compute layout score: buildings and area add points; violations subtract heavily."""
        score = 0.0
        
        num_buildings = len(layout.buildings)
        total_area = layout.total_area()
        
        base_score = num_buildings * 100.0 + total_area * 0.1
        
        if evaluation.all_passed():
            score = base_score
        else:
            violation_penalty = 0.0
            
            if not evaluation.rule1_inside_site.passed:
                num_violations = len(evaluation.rule1_inside_site.diagnostics["violations"])
                violation_penalty += num_violations * 10000.0
            
            if not evaluation.rule5_plaza_overlap.passed:
                num_violations = len(evaluation.rule5_plaza_overlap.diagnostics["violations"])
                violation_penalty += num_violations * 10000.0
            
            if not evaluation.rule2_building_separation.passed:
                num_violations = len(evaluation.rule2_building_separation.diagnostics["violations"])
                total_shortfall = sum(v["shortfall"] for v in 
                                     evaluation.rule2_building_separation.diagnostics["violations"])
                violation_penalty += num_violations * 1000.0 + total_shortfall * 50.0
            
            if not evaluation.rule3_boundary_distance.passed:
                num_violations = len(evaluation.rule3_boundary_distance.diagnostics["violations"])
                total_shortfall = sum(v["shortfall"] for v in 
                                     evaluation.rule3_boundary_distance.diagnostics["violations"])
                violation_penalty += num_violations * 1000.0 + total_shortfall * 50.0
            
            if not evaluation.rule4_neighbour_mix.passed:
                num_violations = len(evaluation.rule4_neighbour_mix.diagnostics["violations"])
                total_excess = sum(v["excess"] for v in 
                                  evaluation.rule4_neighbour_mix.diagnostics["violations"])
                violation_penalty += num_violations * 500.0 + total_excess * 10.0
            
            score = base_score - violation_penalty
        
        return score
    
    def get_top_layouts(self, num_layouts: int, num_candidates: int = 1000, 
                       max_buildings: int = 20) -> List[Layout]:
        """Generate and return top N layouts."""
        candidates = self.generate_candidates(num_candidates, max_buildings)
        return [c.layout for c in candidates[:num_layouts]]
