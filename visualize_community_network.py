#!/usr/bin/env python3
"""
Community Network Visualization with Titles
Visualizes GraphRAG communities as a network with title callouts and level-based coloring
"""

import pandas as pd
import argparse
from pathlib import Path
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np
from adjustText import adjust_text

# Set publication-quality defaults
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['font.size'] = 9

def load_community_data(data_path):
    """Load communities and community reports from parquet files"""
    data_path = Path(data_path)

    print("Loading communities...")
    communities_df = pd.read_parquet(data_path / "communities.parquet")

    print("Loading community reports...")
    reports_df = pd.read_parquet(data_path / "community_reports.parquet")

    # Drop generic title from communities and use descriptive titles from reports
    if 'title' in communities_df.columns:
        communities_df = communities_df.drop(columns=['title'])

    # Merge to get the descriptive titles, summary, and rank from reports
    merged_df = communities_df.merge(
        reports_df[['community', 'title', 'summary', 'rank']],
        on='community',
        how='left'
    )

    # Fill missing values
    merged_df['title'] = merged_df['title'].fillna('')
    merged_df['summary'] = merged_df['summary'].fillna('')
    merged_df['rank'] = merged_df['rank'].fillna(0)

    print(f"Loaded {len(merged_df)} communities with {merged_df['title'].notna().sum()} having titles")

    return merged_df

def create_community_graph(communities_df, target_level=None, include_all_levels=True):
    """Create NetworkX graph from community hierarchy"""
    G = nx.Graph()

    # Filter to target level if specified
    if target_level is not None and not include_all_levels:
        communities_df = communities_df[communities_df['level'] == target_level].copy()

    print(f"Building graph for {len(communities_df)} communities...")

    # Add nodes with attributes
    for _, comm in communities_df.iterrows():
        node_id = comm['community']
        G.add_node(node_id,
                   level=comm['level'],
                   title=comm['title'],
                   size=comm['size'],
                   parent=comm['parent'],
                   summary=comm.get('summary', ''),
                   rank=comm.get('rank', 0))

    # Add edges based on parent-child relationships (hierarchical structure)
    edge_count = 0
    for _, comm in communities_df.iterrows():
        node_id = comm['community']
        parent_id = comm['parent']

        # Add edge to parent if parent exists in graph
        if parent_id != -1 and parent_id in G.nodes():
            G.add_edge(node_id, parent_id, relationship='parent-child')
            edge_count += 1

    print(f"Added {edge_count} parent-child edges")

    # If no parent-child edges, connect siblings (same level)
    if G.number_of_edges() == 0:
        print("No parent-child relationships found, connecting by shared properties...")
        # Group by level and connect nodes in same level
        for level in communities_df['level'].unique():
            level_nodes = communities_df[communities_df['level'] == level]['community'].tolist()
            # Create sparse connections within level (not fully connected)
            for i, node1 in enumerate(level_nodes):
                # Connect to a few neighbors to create clusters
                for j in range(i+1, min(i+4, len(level_nodes))):
                    node2 = level_nodes[j]
                    G.add_edge(node1, node2, relationship='same-level')

    print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    return G

def get_level_colors():
    """Return distinct colors for each hierarchy level"""
    return {
        0: '#e74c3c',  # Red - Top level
        1: '#3498db',  # Blue - Second level
        2: '#2ecc71',  # Green - Third level
        3: '#f39c12',  # Orange - Leaf level
    }

def compute_sparse_layout(G, layout_type='spring', k_factor=3.0):
    """Compute layout with adjustable sparseness"""
    print(f"Computing {layout_type} layout with k_factor={k_factor}...")

    # Calculate k based on graph size for optimal spacing
    n = G.number_of_nodes()
    k = k_factor / np.sqrt(n) if n > 0 else 1.0

    if layout_type == 'spring':
        # Spring layout with adjustable spacing
        pos = nx.spring_layout(
            G,
            k=k,  # Optimal distance between nodes
            iterations=100,  # More iterations for better convergence
            seed=42,
            scale=2.0  # Overall scale factor
        )
    elif layout_type == 'kamada_kawai':
        pos = nx.kamada_kawai_layout(G, scale=2.0)
    elif layout_type == 'circular':
        pos = nx.circular_layout(G, scale=2.0)
    elif layout_type == 'spectral':
        pos = nx.spectral_layout(G, scale=2.0)
    else:
        raise ValueError(f"Unknown layout: {layout_type}")

    return pos

def truncate_title(title, max_length=40):
    """Truncate title if too long"""
    if len(title) <= max_length:
        return title
    return title[:max_length-3] + "..."

def visualize_communities_with_callouts(G, pos, output_file='community_network.png',
                                       figsize=(20, 16), node_size_scale=50,
                                       show_callouts=True, callout_count=20,
                                       title='Community Network'):
    """Create visualization with community titles as callouts"""

    fig, ax = plt.subplots(figsize=figsize, facecolor='white')

    # Get level colors
    level_colors = get_level_colors()

    # Prepare node data
    node_colors = []
    node_sizes = []

    for node in G.nodes():
        level = G.nodes[node].get('level', 0)
        size = G.nodes[node].get('size', 10)

        node_colors.append(level_colors.get(level, '#95a5a6'))
        # Scale node size based on community size
        node_sizes.append(max(100, min(1000, size * node_size_scale)))

    # Draw edges with improved visibility for print
    edge_weights = []
    for u, v in G.edges():
        edge_weights.append(1.0)

    nx.draw_networkx_edges(
        G, pos,
        width=1.0,
        alpha=0.4,
        edge_color='#7f8c8d',
        ax=ax
    )

    # Draw nodes with darker borders for print clarity
    nx.draw_networkx_nodes(
        G, pos,
        node_color=node_colors,
        node_size=node_sizes,
        alpha=0.85,
        linewidths=2.0,
        edgecolors='#2c3e50',
        ax=ax
    )

    # Add callouts for most important communities
    if show_callouts:
        # Select top communities by rank or size
        nodes_with_rank = [(node, G.nodes[node].get('rank', 0),
                           G.nodes[node].get('size', 0),
                           G.nodes[node].get('title', ''))
                          for node in G.nodes()]

        # Filter out nodes without titles
        nodes_with_titles = [(node, rank, size) for node, rank, size, title in nodes_with_rank if title and title.strip()]

        # Sort by rank (descending) then by size
        nodes_sorted = sorted(nodes_with_titles,
                            key=lambda x: (x[1] if x[1] > 0 else -x[2]),
                            reverse=True)

        # Group nodes by Level 1 branch and select best from each
        import math
        from collections import defaultdict

        branch_groups = defaultdict(list)

        # Group all nodes by their Level 1 parent
        for node, rank, size in nodes_sorted:
            # Trace back to find Level 1 ancestor
            current = node
            level_1_node = None

            for _ in range(10):  # Max depth
                if current not in G.nodes():
                    break
                node_level = G.nodes[current].get('level', 0)
                if node_level == 1:
                    level_1_node = current
                    break
                parent = G.nodes[current].get('parent', -1)
                if parent == -1:
                    break
                current = parent

            # Use level_1_node as key, or node itself if it's top level
            branch_key = level_1_node if level_1_node else node
            branch_groups[branch_key].append((node, rank, size))

        # Select best node from each branch (limit to callout_count branches)
        top_nodes = []
        for branch_key in sorted(branch_groups.keys())[:callout_count]:
            # Get the highest ranked node from this branch
            branch_nodes = branch_groups[branch_key]
            best_node = branch_nodes[0][0]  # Already sorted by rank/size
            top_nodes.append(best_node)

        # Position labels on periphery with leader lines
        # Calculate graph bounds
        x_vals = [pos[node][0] for node in G.nodes()]
        y_vals = [pos[node][1] for node in G.nodes()]
        x_range = max(x_vals) - min(x_vals)
        y_range = max(y_vals) - min(y_vals)
        x_center = (max(x_vals) + min(x_vals)) / 2
        y_center = (max(y_vals) + min(y_vals)) / 2

        # Position labels radially from their actual nodes with overlap prevention
        # First pass: calculate initial positions based on Level 1 -> Level 2 edge angles
        label_data = []
        for node in top_nodes:
            title_text = G.nodes[node].get('title', '')
            if not title_text or not title_text.strip():
                continue

            title_text = truncate_title(title_text, max_length=50)
            level = G.nodes[node].get('level', 0)
            x, y = pos[node]

            # Trace back to find Level 1 and Level 2 ancestors
            current = node
            level_2_node = None
            level_1_node = None

            # Walk up the parent chain
            for _ in range(10):  # Max depth to prevent infinite loop
                if current not in G.nodes():
                    break
                node_level = G.nodes[current].get('level', 0)
                if node_level == 2:
                    level_2_node = current
                elif node_level == 1:
                    level_1_node = current
                    break
                parent = G.nodes[current].get('parent', -1)
                if parent == -1:
                    break
                current = parent

            # Calculate angle based on Level 1 -> Level 2 edge if available
            if level_1_node and level_2_node and level_1_node in pos and level_2_node in pos:
                x1, y1 = pos[level_1_node]
                x2, y2 = pos[level_2_node]
                angle = math.atan2(y2 - y1, x2 - x1)  # Angle of edge from L1 to L2
            else:
                # Fallback to node position from center
                angle = math.atan2(y - y_center, x - x_center)

            label_data.append({
                'node': node,
                'title': title_text,
                'level': level,
                'node_x': x,
                'node_y': y,
                'angle': angle,
                'level_1_parent': level_1_node,
                'level_2_parent': level_2_node
            })

        # Sort by angle to detect nearby labels
        label_data.sort(key=lambda x: x['angle'])

        # Second pass: robust overlap prevention with multiple iterations
        if len(label_data) > 0:
            # Increase minimum spacing to account for text width (labels are ~50 chars)
            # Need more space than just even angular distribution
            min_angle_diff = 2 * math.pi / len(label_data) * 1.1  # 110% of even distribution for safety

            # Multiple passes to resolve all overlaps
            for iteration in range(10):  # More iterations for better convergence
                adjusted = False

                for i in range(len(label_data)):
                    # Check previous label (with wraparound)
                    prev_i = (i - 1) % len(label_data)
                    prev_angle = label_data[prev_i]['angle']
                    current_angle = label_data[i]['angle']

                    # Calculate angle difference (handle wraparound)
                    angle_diff = current_angle - prev_angle
                    if angle_diff < 0:
                        angle_diff += 2 * math.pi

                    # If too close, push current label forward
                    if angle_diff < min_angle_diff:
                        label_data[i]['angle'] = prev_angle + min_angle_diff
                        # Normalize to [0, 2π]
                        while label_data[i]['angle'] >= 2 * math.pi:
                            label_data[i]['angle'] -= 2 * math.pi
                        adjusted = True

                # If no adjustments were made, we're done
                if not adjusted:
                    break

                # Re-sort after each iteration to maintain order
                label_data.sort(key=lambda x: x['angle'])

        # Third pass: position and draw labels
        margin_factor = 1.064  # 15% closer than before
        for data in label_data:
            angle = data['angle']

            # Position label on periphery based on adjusted angle
            label_x = x_center + math.cos(angle) * x_range * margin_factor
            label_y = y_center + math.sin(angle) * y_range * margin_factor

            # Determine text alignment based on position
            if label_x > x_center:
                ha = 'left'
            else:
                ha = 'right'

            if label_y > y_center:
                va = 'bottom'
            else:
                va = 'top'

            # Add high-contrast background box for print readability
            bbox_props = dict(
                boxstyle='round,pad=0.4',
                facecolor='white',
                edgecolor=level_colors.get(data['level'], '#95a5a6'),
                alpha=0.95,
                linewidth=2.0
            )

            # Add annotation with leader line to actual node position
            ax.annotate(
                data['title'],
                xy=(data['node_x'], data['node_y']),
                xytext=(label_x, label_y),
                fontsize=10,
                fontweight='bold',
                bbox=bbox_props,
                ha=ha,
                va=va,
                color='black',
                arrowprops=dict(
                    arrowstyle='->',
                    connectionstyle='arc3,rad=0',
                    color='#2c3e50',
                    alpha=0.7,
                    linewidth=1.2,
                    shrinkA=5,
                    shrinkB=5
                )
            )

    # Create legend for levels
    legend_elements = []
    for level in sorted(level_colors.keys()):
        level_name = {
            0: 'Level 0 (Top)',
            1: 'Level 1',
            2: 'Level 2',
            3: 'Level 3 (Leaf)'
        }.get(level, f'Level {level}')

        # Count nodes at this level
        count = sum(1 for node in G.nodes() if G.nodes[node].get('level') == level)

        if count > 0:
            legend_elements.append(
                mpatches.Patch(
                    color=level_colors[level],
                    label=f'{level_name} (n={count})'
                )
            )

    ax.legend(
        handles=legend_elements,
        loc='upper left',
        bbox_to_anchor=(0.02, 0.98),
        fontsize=11,
        framealpha=0.95,
        edgecolor='#2c3e50',
        fancybox=True
    )

    ax.set_title(title, fontsize=18, fontweight='bold', pad=20)
    ax.axis('off')
    ax.margins(0.18)  # Margins for peripheral labels

    # Save in multiple formats
    base_path = Path(output_file)
    stem = base_path.stem
    directory = base_path.parent

    # Save as PNG
    png_path = directory / f"{stem}.png"
    plt.savefig(png_path, format='png', dpi=300, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    print(f"✓ Saved PNG: {png_path}")

    # Save as PDF (vector format)
    pdf_path = directory / f"{stem}.pdf"
    plt.savefig(pdf_path, format='pdf', bbox_inches='tight',
                facecolor='white', edgecolor='none')
    print(f"✓ Saved PDF: {pdf_path}")

    # Save as SVG (vector format, editable)
    svg_path = directory / f"{stem}.svg"
    plt.savefig(svg_path, format='svg', bbox_inches='tight',
                facecolor='white', edgecolor='none')
    print(f"✓ Saved SVG: {svg_path}")

    plt.close()

def main():
    parser = argparse.ArgumentParser(
        description='Visualize GraphRAG community hierarchy with title callouts',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/graphrag/output
  %(prog)s /path/to/graphrag/output --level 1 --callouts 30
  %(prog)s /path/to/graphrag/output --layout kamada_kawai --k-factor 4.0
  %(prog)s /path/to/graphrag/output --output community_viz.png --figsize 24 20

Layout options:
  spring        - Force-directed layout (default, organic appearance)
  kamada_kawai  - Energy-minimizing layout (clean, aesthetic)
  circular      - Nodes arranged in a circle
  spectral      - Based on graph spectrum (fast)
        """)

    parser.add_argument('data_path',
                       help='Path to GraphRAG output directory containing parquet files')
    parser.add_argument('--output', '-o',
                       default='community_network.png',
                       help='Output file name (default: community_network.png)')
    parser.add_argument('--level', '-l',
                       type=int,
                       help='Show only communities at specific level (0-3), default: show all levels')
    parser.add_argument('--layout',
                       choices=['spring', 'kamada_kawai', 'circular', 'spectral'],
                       default='spring',
                       help='Layout algorithm (default: spring)')
    parser.add_argument('--k-factor',
                       type=float,
                       default=3.0,
                       help='Spacing factor for spring layout (higher = more sparse, default: 3.0)')
    parser.add_argument('--figsize',
                       nargs=2,
                       type=float,
                       default=[20, 16],
                       metavar=('WIDTH', 'HEIGHT'),
                       help='Figure size in inches (default: 20 16)')
    parser.add_argument('--node-size-scale',
                       type=float,
                       default=0.5,
                       help='Node size scaling factor (default: 0.5)')
    parser.add_argument('--callouts',
                       type=int,
                       default=20,
                       help='Number of community title callouts to show (default: 20)')
    parser.add_argument('--no-callouts',
                       action='store_true',
                       help='Hide community title callouts')
    parser.add_argument('--title',
                       default='Community Network Visualization',
                       help='Graph title')

    args = parser.parse_args()

    # Load data
    try:
        communities_df = load_community_data(args.data_path)
    except Exception as e:
        print(f"Error loading data: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # Print summary
    print("\n" + "="*60)
    print("Community Data Summary")
    print("="*60)
    print(f"Total communities: {len(communities_df):,}")
    print("\nBy level:")
    for level in sorted(communities_df['level'].unique()):
        count = len(communities_df[communities_df['level'] == level])
        avg_size = communities_df[communities_df['level'] == level]['size'].mean()
        print(f"  Level {level}: {count:3d} communities (avg size: {avg_size:.0f})")
    print("="*60 + "\n")

    # Create graph
    try:
        G = create_community_graph(communities_df, target_level=args.level,
                                  include_all_levels=(args.level is None))

        if G.number_of_nodes() == 0:
            print("Error: No nodes in graph!")
            return 1

        # Compute layout
        pos = compute_sparse_layout(G, args.layout, args.k_factor)

        # Create visualization
        visualize_communities_with_callouts(
            G, pos,
            output_file=args.output,
            figsize=tuple(args.figsize),
            node_size_scale=args.node_size_scale,
            show_callouts=not args.no_callouts,
            callout_count=args.callouts,
            title=args.title
        )

        print("\n✓ Visualization complete!")
        print(f"  Files saved in: {Path(args.output).parent.absolute()}")

    except Exception as e:
        print(f"Error creating visualization: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0

if __name__ == "__main__":
    exit(main())
