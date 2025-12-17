#!/usr/bin/env python3
"""
GraphRAG Sunburst Visualization
Creates publication-quality radial partition layouts (sunburst diagrams) for hierarchical community data
Optimized for large-scale datasets (thousands of communities)
"""

import pandas as pd
import argparse
from pathlib import Path
import numpy as np
from collections import defaultdict

def load_communities(data_path):
    """Load communities from GraphRAG parquet file"""
    data_path = Path(data_path)
    print("Loading communities...")
    communities_df = pd.read_parquet(data_path / "communities.parquet")
    print(f"Loaded {len(communities_df):,} communities")
    return communities_df

def analyze_hierarchy(communities_df):
    """Analyze the hierarchical structure"""
    print("\n" + "="*60)
    print("Community Hierarchy Analysis")
    print("="*60)

    # Level distribution
    if 'level' in communities_df.columns:
        level_counts = communities_df['level'].value_counts().sort_index()
        print("\nCommunities per level:")
        for level, count in level_counts.items():
            print(f"  Level {level}: {count:,} communities")
        print(f"\nTotal levels: {len(level_counts)}")

    # Size statistics
    if 'size' in communities_df.columns:
        print(f"\nCommunity size statistics:")
        print(f"  Mean: {communities_df['size'].mean():.2f}")
        print(f"  Median: {communities_df['size'].median():.2f}")
        print(f"  Max: {communities_df['size'].max():.0f}")

    print("="*60 + "\n")

def create_plotly_sunburst(communities_df, output_file='sunburst.html'):
    """Create interactive sunburst using Plotly"""
    try:
        import plotly.graph_objects as go
    except ImportError:
        print("Error: plotly not installed. Run: pip install plotly")
        return False

    print("Building sunburst structure...")

    ids = []
    labels = []
    parents = []
    values = []
    colors = []
    hover_texts = []

    # Color palette - gradient by level
    level_colors = {
        0: '#1a1a2e',  # Dark blue
        1: '#16213e',  # Navy
        2: '#0f3460',  # Deep blue
        3: '#533483',  # Purple
        4: '#e94560',  # Red-pink
        5: '#f39c12',  # Orange
        6: '#f1c40f',  # Yellow
        7: '#2ecc71',  # Green
    }

    # Process communities
    max_level = communities_df['level'].max() if 'level' in communities_df.columns else 0

    # Extend color palette if needed
    if max_level >= len(level_colors):
        import matplotlib.cm as cm
        cmap = cm.get_cmap('viridis', max_level + 1)
        for i in range(len(level_colors), max_level + 1):
            level_colors[i] = f'rgb({int(cmap(i)[0]*255)},{int(cmap(i)[1]*255)},{int(cmap(i)[2]*255)})'

    for idx, row in communities_df.iterrows():
        comm_id = str(row.get('id', idx))
        level = row.get('level', 0)

        ids.append(f"c_{comm_id}")

        # Only show labels for higher levels to avoid clutter
        if level <= 2:
            label = row.get('title', row.get('label', f'C{comm_id}'))
            if isinstance(label, str) and len(label) > 30:
                label = label[:27] + '...'
            labels.append(label)
        else:
            labels.append('')  # Hide labels for deep levels

        # Set parent
        if level == 0 or pd.isna(row.get('parent')):
            parents.append('')
        else:
            parent_id = row.get('parent', row.get('parent_id', ''))
            parents.append(f"c_{parent_id}" if parent_id else '')

        # Set value (size of community)
        size_val = row.get('size', 1)
        values.append(max(1, size_val))  # Ensure minimum value of 1

        # Set color
        colors.append(level_colors.get(level, '#95a5a6'))

        # Hover text
        hover_parts = [f"<b>Community {comm_id}</b>"]
        hover_parts.append(f"Level: {level}")
        if 'size' in row:
            hover_parts.append(f"Size: {row['size']}")
        if 'title' in row and pd.notna(row['title']):
            title_text = str(row['title'])[:100]
            hover_parts.append(f"Title: {title_text}")

        hover_texts.append('<br>'.join(hover_parts))

    # Create sunburst figure
    print("Creating sunburst visualization...")
    fig = go.Figure(go.Sunburst(
        ids=ids,
        labels=labels,
        parents=parents,
        values=values,
        branchvalues="total",
        marker=dict(
            colors=colors,
            line=dict(color='white', width=0.5)
        ),
        hovertext=hover_texts,
        hoverinfo="text",
        textfont=dict(size=10, family='Arial, sans-serif'),
        insidetextorientation='radial'
    ))

    # Update layout
    total_communities = len(communities_df)
    fig.update_layout(
        title={
            'text': f'GraphRAG Community Hierarchy<br><sub>{total_communities:,} communities across {max_level + 1} levels</sub>',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 18, 'family': 'Arial, sans-serif', 'color': 'black'}
        },
        width=1000,
        height=1000,
        margin=dict(t=80, l=0, r=0, b=0),
        paper_bgcolor='white',
        font=dict(family='Arial, sans-serif', size=12)
    )

    # Save HTML
    print(f"Saving interactive visualization to {output_file}...")
    fig.write_html(output_file)
    print(f"✓ Saved: {output_file}")

    return fig

def create_static_sunburst(communities_df, output_file='sunburst_static.pdf'):
    """Create static publication-quality sunburst using matplotlib"""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Wedge
    import matplotlib.patches as mpatches

    print("Creating static sunburst visualization...")

    # Set publication quality
    plt.rcParams['figure.dpi'] = 300
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']

    fig, ax = plt.subplots(figsize=(12, 12), subplot_kw=dict(aspect='equal'))

    # Get level statistics
    if 'level' not in communities_df.columns:
        print("Warning: 'level' column not found. Treating all as level 0.")
        communities_df['level'] = 0

    level_groups = communities_df.groupby('level')
    max_level = communities_df['level'].max()

    # Color map
    colors_map = plt.cm.viridis(np.linspace(0.2, 0.9, max_level + 1))

    # Calculate radius for each level
    radius_step = 1.0 / (max_level + 1)

    # Draw each level as concentric rings
    for level in range(max_level + 1):
        level_data = communities_df[communities_df['level'] == level]
        n_communities = len(level_data)

        if n_communities == 0:
            continue

        inner_radius = level * radius_step
        outer_radius = (level + 1) * radius_step

        # Group by parent to create hierarchy
        if 'parent' in level_data.columns and level > 0:
            # Organize by parent
            parent_groups = level_data.groupby('parent')
            angle_offset = 0

            for parent_id, group in parent_groups:
                n_in_group = len(group)
                # Allocate angular space based on group size
                angle_span = (2 * np.pi * n_in_group) / n_communities
                angle_step = angle_span / n_in_group if n_in_group > 0 else 0

                for i in range(n_in_group):
                    theta1 = angle_offset + i * angle_step
                    theta2 = angle_offset + (i + 1) * angle_step

                    wedge = Wedge((0, 0), outer_radius,
                                np.degrees(theta1), np.degrees(theta2),
                                width=outer_radius - inner_radius,
                                facecolor=colors_map[level],
                                edgecolor='white',
                                linewidth=0.3,
                                alpha=0.8)
                    ax.add_patch(wedge)

                angle_offset += angle_span
        else:
            # Divide equally
            angle_step = (2 * np.pi) / n_communities if n_communities > 0 else 0

            for i in range(n_communities):
                theta1 = i * angle_step
                theta2 = (i + 1) * angle_step

                wedge = Wedge((0, 0), outer_radius,
                            np.degrees(theta1), np.degrees(theta2),
                            width=outer_radius - inner_radius,
                            facecolor=colors_map[level],
                            edgecolor='white',
                            linewidth=0.3,
                            alpha=0.8)
                ax.add_patch(wedge)

    # Configure plot
    ax.set_xlim(-1.1, 1.1)
    ax.set_ylim(-1.1, 1.1)
    ax.set_aspect('equal')
    ax.axis('off')

    # Title
    total_communities = len(communities_df)
    plt.title(f'GraphRAG Community Hierarchy\n{total_communities:,} communities across {max_level + 1} levels',
             fontsize=14, fontweight='bold', pad=20)

    # Legend
    level_counts = communities_df['level'].value_counts().sort_index()
    legend_elements = [
        mpatches.Patch(facecolor=colors_map[i], edgecolor='white',
                      label=f'Level {i} (n={level_counts.get(i, 0):,})')
        for i in range(min(max_level + 1, 8))  # Limit legend to 8 levels
    ]

    ax.legend(handles=legend_elements,
             loc='upper left',
             bbox_to_anchor=(1.05, 1),
             fontsize=10,
             framealpha=0.9)

    plt.tight_layout()

    # Save in multiple formats
    base_path = Path(output_file)
    stem = base_path.stem
    directory = base_path.parent

    # PDF (vector)
    pdf_path = directory / f"{stem}.pdf"
    plt.savefig(pdf_path, format='pdf', dpi=300, bbox_inches='tight',
                facecolor='white')
    print(f"✓ Saved PDF: {pdf_path}")

    # PNG (raster)
    png_path = directory / f"{stem}.png"
    plt.savefig(png_path, format='png', dpi=300, bbox_inches='tight',
                facecolor='white')
    print(f"✓ Saved PNG: {png_path}")

    # SVG (vector)
    svg_path = directory / f"{stem}.svg"
    plt.savefig(svg_path, format='svg', bbox_inches='tight',
                facecolor='white')
    print(f"✓ Saved SVG: {svg_path}")

    plt.close()

def export_high_res_plotly(fig, output_base='sunburst_publication'):
    """Export Plotly figure in publication formats (requires kaleido)"""
    try:
        # High-resolution PNG
        png_file = f"{output_base}.png"
        fig.write_image(png_file, width=2400, height=2400, scale=3)
        print(f"✓ Saved high-res PNG: {png_file}")

        # PDF (vector)
        pdf_file = f"{output_base}.pdf"
        fig.write_image(pdf_file, width=1200, height=1200)
        print(f"✓ Saved PDF: {pdf_file}")

        # SVG (vector)
        svg_file = f"{output_base}.svg"
        fig.write_image(svg_file, width=1200, height=1200)
        print(f"✓ Saved SVG: {svg_file}")

        return True
    except Exception as e:
        print(f"Note: Could not export static images. Install kaleido: pip install kaleido")
        print(f"Error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(
        description='Create sunburst visualizations of GraphRAG community hierarchies',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/graphrag/output
  %(prog)s /path/to/graphrag/output --static-only
  %(prog)s /path/to/graphrag/output --output my_sunburst.html
  %(prog)s /path/to/graphrag/output --export-publication

Output formats:
  - Interactive HTML (default)
  - Static PDF, PNG, SVG (with --static-only or --export-publication)
  - High-resolution exports (with --export-publication, requires kaleido)
        """)

    parser.add_argument('data_path',
                       help='Path to GraphRAG output directory')
    parser.add_argument('--output', '-o',
                       default='graphrag_sunburst.html',
                       help='Output HTML file name (default: graphrag_sunburst.html)')
    parser.add_argument('--static-only',
                       action='store_true',
                       help='Create only static matplotlib version (no Plotly)')
    parser.add_argument('--static-output',
                       default='graphrag_sunburst_static.pdf',
                       help='Static output file base name')
    parser.add_argument('--export-publication',
                       action='store_true',
                       help='Export high-resolution publication formats (requires kaleido)')

    args = parser.parse_args()

    # Load data
    try:
        communities_df = load_communities(args.data_path)
    except Exception as e:
        print(f"Error loading communities: {e}")
        return 1

    # Analyze hierarchy
    analyze_hierarchy(communities_df)

    # Create visualizations
    try:
        if not args.static_only:
            # Create interactive Plotly version
            fig = create_plotly_sunburst(communities_df, args.output)

            if args.export_publication and fig:
                print("\nExporting publication formats...")
                export_high_res_plotly(fig, 'sunburst_publication')

        # Always create static version as well
        print("\nCreating static publication version...")
        create_static_sunburst(communities_df, args.static_output)

        print("\n✓ Visualization complete!")

    except Exception as e:
        print(f"Error creating visualization: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0

if __name__ == "__main__":
    exit(main())
