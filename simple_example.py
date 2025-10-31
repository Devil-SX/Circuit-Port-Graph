import networkx as nx
from chforgeer import *
from pathlib import Path

if __name__ == "__main__":
    # Create a sample directed graph with Ports
    G = nx.DiGraph()
    
    top_state = Port(port_name="State", port_dir=PortDir.OUTPUT, module_name="Ctrl")
    rd_addr = Port(port_name="rd_addr", port_dir=PortDir.OUTPUT, module_name="Ctrl")
    wr_addr = Port(port_name="wr_addr", port_dir=PortDir.OUTPUT, module_name="Ctrl")

    com_din = Port(port_name="com_din", port_dir=PortDir.INPUT, module_name="Compute")
    com_dout = Port(port_name="com_dout", port_dir=PortDir.OUTPUT, module_name="Compute")

    buf_rd_rsq = Port(port_name="rd_rsq", port_dir=PortDir.INPUT, module_name="Buffer")
    buf_rd_ack = Port(port_name="rd_ack", port_dir=PortDir.OUTPUT, module_name="Buffer")
    buf_wr_rsq = Port(port_name="wr_rsq", port_dir=PortDir.INPUT, module_name="Buffer")


    # Create Port objects
    ports = [
        top_state,
        rd_addr,
        wr_addr,
        com_din,
        com_dout,
        buf_rd_rsq,
        buf_rd_ack,
        buf_wr_rsq,
    ]
    
    # Add nodes
    for port in ports:
        G.add_node(port)
    
    # Add directed edges
    edges = [
        # intra-module
        (top_state, rd_addr),
        (top_state, wr_addr),
        (com_din, com_dout),
        (buf_rd_rsq, buf_rd_ack),

        # inter-module
        (rd_addr, buf_rd_rsq),
        (buf_rd_ack, com_din),
        (com_dout, buf_wr_rsq),
        (wr_addr, buf_wr_rsq),
    ]
    G.add_edges_from(edges)
    
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)
    file_name = "simple_example.pdf"
    vis_channel_graph(G, output_dir / file_name, title="Simple R/W Example")