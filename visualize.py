"""Visualization of building layouts with rule annotations."""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from typing import List, Optional
from model import Layout, Building
from constraints import RuleChecker, LayoutEvaluation
from geometry import building_to_rect, edge_to_edge_distance, distance_to_boundary, center_distance


def plot_layout(layout: Layout, evaluation: Optional[LayoutEvaluation] = None, 
                ax=None, show_annotations: bool = True):
    """Plot layout with annotations."""
    if ax is None:
        fig, ax = plt.subplots(1, 1, figsize=(14, 10))
    else:
        fig = ax.figure
    
    site = layout.site
    plaza = layout.plaza
    
    if evaluation is None:
        checker = RuleChecker(site, plaza)
        evaluation = checker.evaluate_layout_constraints(layout.buildings)
    
    ax.set_xlim(-10, site.width + 10)
    ax.set_ylim(-10, site.height + 10)
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.2, linestyle='--')
    ax.set_xlabel('Distance (m)', fontsize=11)
    ax.set_ylabel('Distance (m)', fontsize=11)
    
    site_rect = patches.Rectangle((0, 0), site.width, site.height,
                                  linewidth=3, edgecolor='#000000', facecolor='#f8f8f8',
                                  zorder=1)
    ax.add_patch(site_rect)
    ax.text(site.width / 2, -5, 'Site Boundary (200m × 140m)', 
            ha='center', fontsize=10, fontweight='bold')
    
    plaza_x, plaza_y = plaza.get_position(site)
    plaza_patch = patches.Rectangle((plaza_x, plaza_y), plaza.size, plaza.size,
                                    linewidth=2, edgecolor='#ff6b35', facecolor='#ffe5d9',
                                    linestyle='-', zorder=2, alpha=0.8)
    ax.add_patch(plaza_patch)
    ax.text(plaza_x + plaza.size / 2, plaza_y + plaza.size / 2, 
            'Central Plaza\n(40m × 40m)', ha='center', va='center',
            fontsize=9, fontweight='bold', color='#8b4513')
    
    tower_A_color = '#2e7d32'
    tower_B_color = '#1976d2'
    
    for i, building in enumerate(layout.buildings):
        color = tower_A_color if building.building_type == "A" else tower_B_color
        building_patch = patches.Rectangle((building.x, building.y), 
                                          building.width, building.height,
                                          linewidth=2, edgecolor='#000000', 
                                          facecolor=color, alpha=0.75, zorder=3)
        ax.add_patch(building_patch)
        
        center = building.center()
        ax.text(center[0], center[1], f'Tower {building.building_type}',
               ha='center', va='center', fontsize=9, fontweight='bold', 
               color='white', zorder=4)
    
    if show_annotations:
        _annotate_distances(ax, layout, evaluation)
        _add_rule_status(ax, layout, evaluation, site)
    
    ax.set_title('Building Layout', fontsize=14, fontweight='bold', pad=20)
    
    legend_elements = [
        patches.Patch(facecolor=tower_A_color, edgecolor='black', label='Tower A (30m × 20m)'),
        patches.Patch(facecolor=tower_B_color, edgecolor='black', label='Tower B (20m × 20m)'),
        patches.Patch(facecolor='#ffe5d9', edgecolor='#ff6b35', label='Central Plaza (40m × 40m)')
    ]
    ax.legend(handles=legend_elements, loc='upper left', fontsize=9, framealpha=0.9)
    
    return ax


def _annotate_distances(ax, layout: Layout, evaluation: LayoutEvaluation):
    """Annotate only critical distances (violations or tightest cases)."""
    site = layout.site
    checker = RuleChecker(site, layout.plaza)
    buildings = layout.buildings
    
    critical_distances = []
    
    for i in range(len(buildings)):
        for j in range(i + 1, len(buildings)):
            building, other = buildings[i], buildings[j]
            building_rect = building_to_rect(building)
            other_rect = building_to_rect(other)
            dist = edge_to_edge_distance(building_rect, other_rect)
            
            if dist < checker.min_building_separation:
                critical_distances.append(('building', i, j, dist, building, other))
    
    for i, building in enumerate(buildings):
        building_rect = building_to_rect(building)
        boundary_dist = distance_to_boundary(building_rect, site)
        if boundary_dist < checker.min_boundary_distance:
            critical_distances.append(('boundary', i, None, boundary_dist, building, None))
    
    critical_distances.sort(key=lambda x: x[3])
    
    for dist_type, idx1, idx2, dist, building, other in critical_distances[:2]:
        if dist_type == 'building':
            c1 = building.center()
            c2 = other.center()
            mid_x, mid_y = (c1[0] + c2[0]) / 2, (c1[1] + c2[1]) / 2
            ax.plot([c1[0], c2[0]], [c1[1], c2[1]], color='red', 
                   linestyle='--', linewidth=1.5, alpha=0.6, zorder=2)
            ax.text(mid_x, mid_y, f'{dist:.1f}m', 
                   fontsize=8, ha='center', va='center',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', 
                           edgecolor='red', linewidth=1.5, alpha=0.9),
                   fontweight='bold', color='red', zorder=5)
        else:
            center = building.center()
            side = _find_closest_boundary_side(building, site)
            offset = 15
            if side == 'left':
                ax.annotate(f'{dist:.1f}m', 
                           xy=(building.x, center[1]), xytext=(building.x - offset, center[1]),
                           arrowprops=dict(arrowstyle='->', color='red', lw=1.5),
                           fontsize=8, ha='right', va='center',
                           bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.9),
                           fontweight='bold', color='red')
    
    for violation in evaluation.rule4_neighbour_mix.diagnostics.get("violations", []):
        tower_A_idx = violation["tower_A_index"]
        building_A = buildings[tower_A_idx]
        center_A = building_A.center()
        ax.plot(center_A[0], center_A[1], 'rx', markersize=12, markeredgewidth=2, zorder=6)


def _find_closest_boundary_side(building: Building, site) -> str:
    """Find which site boundary is closest to the building."""
    dist_left = building.x
    dist_right = site.width - (building.x + building.width)
    dist_bottom = building.y
    dist_top = site.height - (building.y + building.height)
    
    min_dist = min(dist_left, dist_right, dist_bottom, dist_top)
    if min_dist == dist_left:
        return 'left'
    elif min_dist == dist_right:
        return 'right'
    elif min_dist == dist_bottom:
        return 'bottom'
    else:
        return 'top'


def _add_rule_status(ax, layout: Layout, evaluation: LayoutEvaluation, site):
    """Add rule status summary as text box."""
    status_text = "Rule Status:\n"
    status_text += "━━━━━━━━━━━━━━━━\n"
    
    rules = [
        ("1. Inside Site", evaluation.rule1_inside_site.passed, 
         len(evaluation.rule1_inside_site.diagnostics.get("violations", []))),
        ("2. Building Separation (≥15m)", evaluation.rule2_building_separation.passed,
         len(evaluation.rule2_building_separation.diagnostics.get("violations", []))),
        ("3. Boundary Distance (≥10m)", evaluation.rule3_boundary_distance.passed,
         len(evaluation.rule3_boundary_distance.diagnostics.get("violations", []))),
        ("4. Neighbour-Mix (A→B ≤60m)", evaluation.rule4_neighbour_mix.passed,
         len(evaluation.rule4_neighbour_mix.diagnostics.get("violations", []))),
        ("5. Plaza Overlap", evaluation.rule5_plaza_overlap.passed,
         len(evaluation.rule5_plaza_overlap.diagnostics.get("violations", [])))
    ]
    
    for rule_name, passed, violations in rules:
        status = "✓ PASS" if passed else f"✗ FAIL ({violations})"
        color = '#2e7d32' if passed else '#d32f2f'
        status_text += f"{rule_name}: {status}\n"
    
    status_text += "━━━━━━━━━━━━━━━━\n"
    count_A, count_B = layout.get_counts()
    status_text += f"Buildings: {count_A} Tower A, {count_B} Tower B\n"
    status_text += f"Total Area: {layout.total_area():.0f} m²\n"
    status_text += f"Overall: {'VALID' if evaluation.all_passed() else 'INVALID'}"
    
    overall_color = '#2e7d32' if evaluation.all_passed() else '#d32f2f'
    
    ax.text(site.width + 5, site.height - 5, status_text,
           fontsize=9, va='top', ha='left',
           bbox=dict(boxstyle='round,pad=0.8', facecolor='white', 
                   edgecolor=overall_color, linewidth=3, alpha=0.95),
           family='monospace',
           color='#000000')


def plot_layouts(layouts: List[Layout], show_annotations: bool = True):
    """Plot multiple layouts in a grid with rule evaluations."""
    n = len(layouts)
    cols = min(2, n)
    rows = (n + cols - 1) // cols
    
    fig, axes = plt.subplots(rows, cols, figsize=(16 * cols, 10 * rows))
    if n == 1:
        axes = [axes]
    else:
        axes = axes.flatten()
    
    checker = RuleChecker(layouts[0].site, layouts[0].plaza)
    
    for idx, layout in enumerate(layouts):
        ax = axes[idx]
        evaluation = checker.evaluate_layout_constraints(layout.buildings)
        plot_layout(layout, evaluation, ax, show_annotations)
        
        count_A, count_B = layout.get_counts()
        title = f'Layout {idx + 1}'
        if not evaluation.all_passed():
            title += ' ⚠ INVALID'
        ax.set_title(title, fontsize=12, fontweight='bold', pad=10)
    
    for idx in range(n, len(axes)):
        axes[idx].axis('off')
    
    plt.tight_layout()
    return fig


def print_layout_stats(layout: Layout, evaluation: LayoutEvaluation = None):
    """Print concise statistics for a layout."""
    if evaluation is None:
        checker = RuleChecker(layout.site, layout.plaza)
        evaluation = checker.evaluate_layout_constraints(layout.buildings)
    
    count_A, count_B = layout.get_counts()
    total_area = layout.total_area()
    
    print(f"  Tower A: {count_A}")
    print(f"  Tower B: {count_B}")
    print(f"  Total built area: {total_area:.0f} m²")
    print(f"\n  Rule Status:")
    print(f"    Rule 1 (Inside site):        {'PASS' if evaluation.rule1_inside_site.passed else 'FAIL'}")
    print(f"    Rule 2 (Building separation): {'PASS' if evaluation.rule2_building_separation.passed else 'FAIL'}")
    print(f"    Rule 3 (Boundary distance):  {'PASS' if evaluation.rule3_boundary_distance.passed else 'FAIL'}")
    print(f"    Rule 4 (Neighbour-mix):      {'PASS' if evaluation.rule4_neighbour_mix.passed else 'FAIL'}")
    print(f"    Rule 5 (Plaza overlap):       {'PASS' if evaluation.rule5_plaza_overlap.passed else 'FAIL'}")
    print(f"    Overall:                      {'VALID' if evaluation.all_passed() else 'INVALID'}")
