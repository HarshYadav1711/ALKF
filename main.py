"""Main script to generate and visualize building layouts."""

from model import Site, Plaza
from generator import RandomizedSearchGenerator
from visualize import plot_layout, print_layout_stats
from constraints import RuleChecker
import matplotlib.pyplot as plt


def main():
    site = Site()
    plaza = Plaza()
    
    print("="*70)
    print("Layout Generator - Deterministic Output")
    print("="*70)
    
    generator = RandomizedSearchGenerator(site, plaza, seed=42)
    checker = RuleChecker(site, plaza)
    
    print("\nGenerating layouts using randomized search...")
    layouts = generator.get_top_layouts(num_layouts=2, num_candidates=500, max_buildings=15)
    
    print(f"Generated {len(layouts)} distinct layouts\n")
    
    for i, layout in enumerate(layouts, 1):
        evaluation = checker.evaluate_layout_constraints(layout.buildings)
        
        print("="*70)
        print(f"Layout {i}")
        print("="*70)
        print_layout_stats(layout, evaluation)
        print()
        
        fig, ax = plt.subplots(1, 1, figsize=(14, 10))
        plot_layout(layout, evaluation, ax, show_annotations=True)
        filename = f'layout_{i}.png'
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"Visualization saved to '{filename}'")
        print()
    
    print("="*70)
    print("All layouts generated and saved.")
    print("="*70)
    
    plt.show()


if __name__ == "__main__":
    main()
