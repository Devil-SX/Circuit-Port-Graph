import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
import colorsys
from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path
import numpy as np
from .datasture import *

# Colors
INTER_BP_COLOR = "red"  # Edges in back-pressure upstream paths
INTER_COLOR = "lightcoral"  # Other inter-module edges (light red)
INTRA_COLOR = "grey"
INTRA_COLOR_NO_CONNECT = "lightgrey"


def draw_curved_arrow(
    ax, pos, start, end, color="gray", inside=True, radius=1.0, offset=0.3
):
    """
    Draw a curved arrow between two nodes using a quadratic Bezier curve based on angular midpoint.
    - inside=True: curve bends INSIDE the circle (toward center).
    - inside=False: curve bends OUTSIDE the circle (away from center).
    """
    x1, y1 = pos[start]
    x2, y2 = pos[end]

    # Calculate angles for start and end nodes
    theta1 = np.arctan2(y1, x1)
    theta2 = np.arctan2(y2, x2)

    # Compute average angle, handling wrap-around (angles crossing ±π)
    delta_theta = theta2 - theta1
    if delta_theta > np.pi:
        delta_theta -= 2 * np.pi
    elif delta_theta < -np.pi:
        delta_theta += 2 * np.pi
    theta_mid = theta1 + delta_theta / 2

    # Calculate control point radius
    ctrl_radius = radius - offset if inside else radius + 3 * offset

    # Control point position at midpoint angle with adjusted radius
    control_x = ctrl_radius * np.cos(theta_mid)
    control_y = ctrl_radius * np.sin(theta_mid)

    # Define Bezier curve: start -> control -> end
    verts = [(x1, y1), (control_x, control_y), (x2, y2)]
    codes = [Path.MOVETO, Path.CURVE3, Path.CURVE3]
    path = Path(verts, codes)

    # Create arrow patch
    arrow = FancyArrowPatch(
        path=path,
        color=color,
        arrowstyle="-|>,head_length=1.2,head_width=0.5",
        mutation_scale=20,
        linewidth=1.5,
    )
    ax.add_patch(arrow)


def compute_layout_data(G):
    """
    Compute node positions on a circle and assign colors based on modules.
    Returns a dictionary containing positions, node colors, module colors, module labels, module label positions, and ordered nodes.
    """
    # Collect nodes by module
    modules = defaultdict(list)
    for node in G.nodes:
        module = node.module_name
        modules[module].append(node)

    # Generate distinct colors for each module
    num_modules = len(modules)
    module_colors = {}
    for i, module in enumerate(sorted(modules.keys())):
        hue = i / max(1, num_modules)
        rgb = colorsys.hsv_to_rgb(hue, 0.7, 0.9)
        module_colors[module] = "#{:02x}{:02x}{:02x}".format(
            int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255)
        )

    # Assign node colors
    node_colors = [module_colors[node.module_name] for node in G.nodes]

    # Compute node positions on circle
    pos = {}
    radius = 1.0
    total_nodes = len(G.nodes)

    # Sort modules and assign continuous angular segments
    sorted_modules = sorted(modules.keys())
    nodes_per_module = [len(modules[m]) for m in sorted_modules]
    total_nodes_sum = sum(nodes_per_module)

    # Calculate angular spacing per node
    angle_per_node = 2 * np.pi / total_nodes_sum if total_nodes_sum > 0 else 0
    current_angle = 0

    # Assign positions, ensuring modules are contiguous
    all_nodes_ordered = []
    for module in sorted_modules:
        # Sort nodes by out-degree within module to reduce crossings
        nodes_in_module = sorted(
            modules[module], key=lambda n: G.out_degree(n), reverse=True
        )
        all_nodes_ordered.extend(nodes_in_module)

    # Assign positions to nodes
    for i, node in enumerate(all_nodes_ordered):
        angle = current_angle + (i + 0.5) * angle_per_node
        x = radius * np.cos(angle)
        y = radius * np.sin(angle)
        pos[node] = (x, y)

    # Compute module label positions (centroid angle)
    current_node_idx = 0
    module_labels = {}
    module_label_pos = {}
    for module in sorted_modules:
        num_nodes = len(modules[module])
        if num_nodes > 0:
            module_angle = (
                current_angle + (current_node_idx + num_nodes / 2) * angle_per_node
            )
            # Push module labels farther out so they don't overlap nodes
            label_radius = 1.25 * radius
            module_labels[module] = module
            module_label_pos[module] = (
                label_radius * np.cos(module_angle),
                label_radius * np.sin(module_angle),
            )
        current_node_idx += num_nodes

    return {
        "pos": pos,
        "node_colors": node_colors,
        "module_colors": module_colors,
        "module_labels": module_labels,
        "module_label_pos": module_label_pos,
        "all_nodes_ordered": all_nodes_ordered,
    }


# --- Modified Graph Visualization ---
def draw_graph(ax, G, layout):
    """
    Draw the circular graph with nodes, edges, and module labels with increased margins.
    """
    radius = 1.0
    # Draw circle boundary first to ensure it is at the bottom
    circle = plt.Circle(
        (0, 0), radius, fill=False, linestyle="-", color="lightgray", linewidth=2
    )
    ax.add_patch(circle)

    # Identify back-pressure upstream edges: find all predecessors of back-pressured nodes
    filled_nodes = [node for node in G.nodes if getattr(node, "back_pressure", False)]
    bp_upstream_edges = set()
    if filled_nodes:
        # Use reversed graph to find all nodes that can reach each back-pressure node
        Grev = G.reverse()
        upstream_nodes_total = set()
        for bp in filled_nodes:
            if bp in Grev:
                upstream_nodes = set(nx.dfs_preorder_nodes(Grev, source=bp))
                upstream_nodes_total.update(upstream_nodes)
        # Any edge in G between nodes in upstream_nodes_total is considered part of upstream paths
        for u in upstream_nodes_total:
            for v in G.successors(u):
                if v in upstream_nodes_total:
                    bp_upstream_edges.add((u, v))

    # Draw curved edges with arrows
    for edge in G.edges:
        start, end = edge
        i2o = start.port_dir == PortDir.INPUT and end.port_dir == PortDir.OUTPUT
        i2i = start.port_dir == PortDir.INPUT and end.port_dir == PortDir.INPUT
        o2i = start.port_dir == PortDir.OUTPUT and end.port_dir == PortDir.INPUT
        o2o = start.port_dir == PortDir.OUTPUT and end.port_dir == PortDir.OUTPUT

        inside = o2i
        # Inter-module edges: red if part of back-pressure upstream paths, else light red
        if start.module_name != end.module_name:
            color = INTER_BP_COLOR if (start, end) in bp_upstream_edges else INTER_COLOR
        else:
            color = INTRA_COLOR
        draw_curved_arrow(
            ax,
            layout["pos"],
            start,
            end,
            color=color,
            inside=inside,
            radius=radius,
            offset=0.3,
        )

    # Note: filled_nodes variable reused later when drawing nodes

    # Draw nodes: use filled circles when back_pressure is True, hollow circles otherwise
    node_sizes = 600
    # Collect filled/hollow lists
    filled_nodes = [node for node in G.nodes if getattr(node, "back_pressure", False)]
    hollow_nodes = [
        node for node in G.nodes if not getattr(node, "back_pressure", False)
    ]

    # Draw filled nodes
    if filled_nodes:
        nx.draw_networkx_nodes(
            G,
            layout["pos"],
            nodelist=filled_nodes,
            node_color=[
                layout["node_colors"][list(G.nodes).index(n)] for n in filled_nodes
            ],
            node_size=node_sizes,
            node_shape="o",
            ax=ax,
        )
    # Draw hollow nodes (edgecolors set to module color, facecolor 'none')
    if hollow_nodes:
        # Map hollow nodes to their module colors
        hollow_colors = [
            layout["module_colors"][getattr(n, "module_name")] for n in hollow_nodes
        ]
        nx.draw_networkx_nodes(
            G,
            layout["pos"],
            nodelist=hollow_nodes,
            node_color="none",
            node_size=node_sizes,
            node_shape="o",
            edgecolors=hollow_colors,
            linewidths=1.5,
            ax=ax,
        )

    # Draw node labels using port_name with offset from node center
    labels = {node: node.port_name for node in G.nodes}
    offset_distance = 0.15  # Adjust this value to control the offset distance
    for node, label_text in labels.items():
        x, y = layout["pos"][node]
        # Compute radial offset direction
        angle = np.arctan2(y, x)
        offset_x = offset_distance * np.cos(angle)
        offset_y = offset_distance * np.sin(angle)
        ax.text(
            x + offset_x,
            y + offset_y,
            label_text,
            fontsize=9,
            fontweight="bold",
            horizontalalignment="center",
            verticalalignment="center",
        )

    # Draw module labels
    for module, label in layout["module_labels"].items():
        ax.text(
            layout["module_label_pos"][module][0],
            layout["module_label_pos"][module][1],
            label,
            fontsize=12,
            fontweight="bold",
            color=layout["module_colors"][module],
            bbox=dict(facecolor="white", alpha=0.8, edgecolor="none"),
            horizontalalignment="center",
            verticalalignment="center",
        )

    # Increase margins by expanding the axis limits
    ax.set_xlim(
        -1.8, 1.8
    )  # Increased from (-1.5, 1.5) to provide more horizontal space
    ax.set_ylim(-1.8, 1.8)  # Increased from (-1.5, 1.5) to provide more vertical space
    ax.axis("equal")


class EdgeType:
    INTRA_NO_CONNECT = -2
    INTRA_CONNECT = -1
    NO_CONNECT = 0
    INTER_NO_BP = 2
    INTER_BP = 3


colors_map = {
    EdgeType.INTRA_NO_CONNECT: INTRA_COLOR_NO_CONNECT,
    EdgeType.INTRA_CONNECT: INTRA_COLOR,
    EdgeType.NO_CONNECT: "white",
    EdgeType.INTER_NO_BP: "salmon",
    EdgeType.INTER_BP: INTER_BP_COLOR,
}


def get_adjmatrix(G, layout):
    n = len(layout["all_nodes_ordered"])
    adj_matrix = np.zeros((n, n))

    node_to_idx = {node: i for i, node in enumerate(layout["all_nodes_ordered"])}

    for i in range(n):
        for j in range(n):
            if (
                layout["all_nodes_ordered"][i].module_name
                == layout["all_nodes_ordered"][j].module_name
            ):
                adj_matrix[i, j] = EdgeType.INTRA_NO_CONNECT

    # Base classification of edges
    for start, end in G.edges:
        i = node_to_idx[start]
        j = node_to_idx[end]

        i2o = start.port_dir == PortDir.INPUT and end.port_dir == PortDir.OUTPUT
        o2i = start.port_dir == PortDir.OUTPUT and end.port_dir == PortDir.INPUT
        o2o = start.port_dir == PortDir.OUTPUT and end.port_dir == PortDir.OUTPUT
        # Default mapping: -1 INPUT->OUTPUT (red-ish), 1 OUTPUT->INPUT or other connected, 0 none
        if o2i:
            adj_matrix[i, j] = EdgeType.INTER_NO_BP
        elif i2o or o2o:
            adj_matrix[i, j] = EdgeType.INTRA_CONNECT
        else:
            adj_matrix[i, j] = EdgeType.NO_CONNECT

    # Mark BP upstream edges (use value -2) similar to draw_graph
    filled_nodes = [node for node in G.nodes if getattr(node, "back_pressure", False)]
    bp_upstream_edges = set()

    if filled_nodes:
        for bp in filled_nodes:
            nodes = nx.ancestors(G, bp)
            if nodes:
                Gr = G.reverse(copy=True)
                rev_edges = list(nx.bfs_edges(Gr, bp))
                edges = [(v, u) for u, v in rev_edges]
                bp_upstream_edges.update(set(edges))

    for u, v in bp_upstream_edges:
        i = node_to_idx[u]
        j = node_to_idx[v]
        if u.module_name != v.module_name:
            adj_matrix[i, j] = EdgeType.INTER_BP
        else:
            pass
            # adj_matrix[i, j] = 1


# --- Modified Heatmap Visualization ---
def draw_heatmap(ax, G, layout):
    """
    Draw the adjacency matrix heatmap with colored axis labels and increased margins.
    """
    adj_matrix = get_adjmatrix(G, layout)

    from matplotlib.colors import ListedColormap, BoundaryNorm

    values = sorted(colors_map.keys())
    # Create colormap from colors_map values in order of sorted keys
    cmap = ListedColormap([colors_map[val] for val in values])
    # Generate boundaries: midpoints between consecutive values, with padding
    boundaries = (
        [values[0] - 0.5]
        + [(values[i] + values[i + 1]) / 2 for i in range(len(values) - 1)]
        + [values[-1] + 0.5]
    )
    norm = BoundaryNorm(boundaries, cmap.N)

    im = ax.imshow(adj_matrix, cmap=cmap, norm=norm)

    # Set ticks and labels
    tick_labels = [node.port_name for node in layout["all_nodes_ordered"]]
    ax.set_xticks(np.arange(n))
    ax.set_yticks(np.arange(n))

    # Color the tick labels by module
    for i, label in enumerate(tick_labels):
        module = layout["all_nodes_ordered"][i].module_name
        color = layout["module_colors"][module]
        # get_xticklabels may be empty until set_xticklabels is called; set colors after creating labels
        pass

    ax.set_xticklabels(
        tick_labels, rotation=45, ha="right", fontsize=12, fontweight="bold"
    )
    ax.set_yticklabels(tick_labels, fontsize=12, fontweight="bold")

    # Now color the tick labels by module
    for i in range(n):
        module = layout["all_nodes_ordered"][i].module_name
        color = layout["module_colors"][module]
        ax.get_xticklabels()[i].set_color(color)
        ax.get_yticklabels()[i].set_color(color)

    ax.tick_params(axis="x", which="major", pad=10)
    ax.tick_params(axis="y", which="major", pad=10)

    return im


# --- Modified Main Visualization Function ---
def vis_channel_graph(G, save_path, title="Graph Visualization"):
    """
    Visualizes a directed graph on a circular boundary on the left, and its adjacency matrix as a heatmap on the right.
    Nodes with the same module_name are placed closely together on the circle,
    with the same color. Module names are shown as labels with matching colors.
    Nodes within a module are sorted by out-degree to reduce edge crossings.
    Edges from OUTPUT to INPUT are drawn inside the circle (blue), others outside (red).

    Heatmap: Adjacency matrix where OUTPUT->INPUT = 1 (grey), INPUT->OUTPUT = -1 (red), others = 0 (white).
    Intra-module no-edge areas are colored lightgray.
    Axis labels colored by module.

    :param G: networkx.DiGraph with nodes as Port objects.
    :param save_path: Path to save the visualization.
    :param title: Title for the entire figure.
    """
    # Create figure with two subplots
    fig, axs = plt.subplots(
        1, 2, figsize=(22, 12)
    )  # Increased figure size for better spacing
    ax_graph = axs[0]
    ax_heatmap = axs[1]

    # Compute layout data
    layout = compute_layout_data(G)

    # Draw graph and heatmap
    draw_graph(ax_graph, G, layout)
    draw_heatmap(ax_heatmap, G, layout)

    # Set the shared title for the entire figure
    fig.suptitle(title, fontsize=16, fontweight="bold")

    # Adjust layout with extra padding to prevent clipping
    plt.tight_layout(pad=4.0, w_pad=4.0, h_pad=4.0)  # Increased padding
    plt.savefig(
        save_path, bbox_inches="tight"
    )  # Use bbox_inches='tight' to ensure all elements are included
