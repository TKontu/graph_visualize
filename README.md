# GraphRAG Visualization Tool

A Python tool to create publication-quality static visualizations from Microsoft GraphRAG parquet files.

## Features

- **Publication-ready output**: High-resolution PNG (300 DPI), PDF (vector), and SVG formats
- **Multiple layout algorithms**: Spring, Kamada-Kawai, Circular, Shell, and Spectral
- **Community coloring**: Nodes are colored by their community assignments
- **Professional styling**: Clean, academic paper-ready visualizations
- **Flexible filtering**: Control number of nodes, minimum edges, and more

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

Basic usage with your GraphRAG data:

```bash
python visualize_graphrag.py /mnt/fileintel/graphrag_index/6525aacb-55b1-4a88-aaaa-a4211d03beba/output
```

This will create three files:
- `graphrag_visualization.png` - High-res raster (300 DPI)
- `graphrag_visualization.pdf` - Vector format (best for papers)
- `graphrag_visualization.svg` - Editable vector format

## Usage Examples

### Different layouts

```bash
# Force-directed layout (default, organic look)
python visualize_graphrag.py /path/to/output --layout spring

# Kamada-Kawai (clean, aesthetic, good for papers)
python visualize_graphrag.py /path/to/output --layout kamada_kawai

# Communities in shells
python visualize_graphrag.py /path/to/output --layout shell
```

### Control graph size

```bash
# Show only top 200 most connected nodes
python visualize_graphrag.py /path/to/output --max-nodes 200

# Remove nodes with fewer than 2 connections
python visualize_graphrag.py /path/to/output --min-edges 2

# Combine both
python visualize_graphrag.py /path/to/output --max-nodes 150 --min-edges 2
```

### Customize appearance

```bash
# Larger figure for presentation
python visualize_graphrag.py /path/to/output --figsize 20 15

# Larger nodes
python visualize_graphrag.py /path/to/output --node-size 500

# Hide labels for cleaner look
python visualize_graphrag.py /path/to/output --no-labels

# Custom title
python visualize_graphrag.py /path/to/output --title "Knowledge Graph: Research Papers"

# Custom output file
python visualize_graphrag.py /path/to/output --output figures/figure1.png
```

## Layout Algorithm Guide

| Layout | Best For | Characteristics |
|--------|----------|----------------|
| `spring` | General use | Force-directed, organic appearance |
| `kamada_kawai` | Publications | Energy-minimizing, very clean |
| `circular` | Small graphs | Nodes in a circle, simple |
| `shell` | Community structure | Communities in concentric shells |
| `spectral` | Fast preview | Based on graph Laplacian, fast |

## Tips for Papers

1. **Use vector formats**: The PDF output is best for LaTeX papers
2. **Kamada-Kawai layout**: Often produces the cleanest results
3. **Filter large graphs**: Use `--max-nodes 200` for readability
4. **Consider no labels**: For large graphs, use `--no-labels` and describe patterns in caption
5. **Adjust figure size**: Match your paper's column width with `--figsize`

## Example Workflow

```bash
# Create multiple versions to choose from
python visualize_graphrag.py /path/to/output --layout spring --max-nodes 200 -o fig1_spring.png
python visualize_graphrag.py /path/to/output --layout kamada_kawai --max-nodes 200 -o fig1_kk.png
python visualize_graphrag.py /path/to/output --layout shell --max-nodes 200 -o fig1_shell.png

# Pick the best one and create high-quality version
python visualize_graphrag.py /path/to/output --layout kamada_kawai --max-nodes 150 \
    --min-edges 2 --figsize 12 10 --title "Knowledge Graph" -o paper_figure1.png
```

## Full Options

```
usage: visualize_graphrag.py [-h] [--output OUTPUT] [--layout {spring,kamada_kawai,circular,shell,spectral}]
                             [--max-nodes MAX_NODES] [--min-edges MIN_EDGES] [--figsize WIDTH HEIGHT]
                             [--node-size NODE_SIZE] [--edge-width EDGE_WIDTH] [--no-labels] [--title TITLE]
                             data_path

positional arguments:
  data_path             Path to GraphRAG output directory containing parquet files

optional arguments:
  -h, --help            show this help message and exit
  --output OUTPUT, -o OUTPUT
                        Output file name (default: graphrag_visualization.png)
  --layout {spring,kamada_kawai,circular,shell,spectral}, -l {spring,kamada_kawai,circular,shell,spectral}
                        Layout algorithm (default: spring)
  --max-nodes MAX_NODES, -n MAX_NODES
                        Maximum number of nodes to display (shows most connected)
  --min-edges MIN_EDGES, -m MIN_EDGES
                        Minimum edges per node (default: 0)
  --figsize WIDTH HEIGHT
                        Figure size in inches (default: 16 12)
  --node-size NODE_SIZE
                        Node size (default: 300)
  --edge-width EDGE_WIDTH
                        Edge width (default: 1.0)
  --no-labels           Hide node labels
  --title TITLE         Graph title
```

## Output Files

The script generates three formats simultaneously:
- **PNG**: High-resolution raster (300 DPI), good for quick viewing
- **PDF**: Vector format, perfect for LaTeX and academic papers
- **SVG**: Vector format, editable in Inkscape/Illustrator

All formats are created from the same visualization with identical appearance.
