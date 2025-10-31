import networkx as nx
from chforgeer import *
from pathlib import Path

if __name__ == "__main__":

    top_state = Port(port_name="State", port_dir=PortDir.OUTPUT, module_name="Ctrl")
    if_lbuf_rd_addr = Port(
        port_name="if_lbuf_rd_addr", port_dir=PortDir.OUTPUT, module_name="Ctrl"
    )
    of_lbuf_wr_addr = Port(
        port_name="of_lbuf_wr_addr", port_dir=PortDir.OUTPUT, module_name="Ctrl"
    )
    if_local_wr_addr = Port(
        port_name="if_local_wr_addr", port_dir=PortDir.OUTPUT, module_name="Ctrl"
    )
    if_local_rd_addr = Port(
        port_name="if_local_rd_addr", port_dir=PortDir.OUTPUT, module_name="Ctrl"
    )
    cw_wr_addr = Port(
        port_name="cw_wr_addr", port_dir=PortDir.OUTPUT, module_name="Ctrl"
    )

    fs_din = Port(port_name="fs_din", port_dir=PortDir.INPUT, module_name="FindScale")
    fs_dout = Port(
        port_name="fs_dout", port_dir=PortDir.OUTPUT, module_name="FindScale"
    )

    quant_fp_din = Port(
        port_name="quant_fp_din", port_dir=PortDir.INPUT, module_name="Quantize"
    )
    quant_scale_din = Port(
        port_name="quant_scale_din", port_dir=PortDir.INPUT, module_name="Quantize"
    )
    quant_int_dout = Port(
        port_name="quant_int_dout", port_dir=PortDir.OUTPUT, module_name="Quantize"
    )

    lbuf_rd_rsq = Port(
        port_name="lbuf_rd_rsq",
        port_dir=PortDir.INPUT,
        module_name="Buffer",
        back_pressure=True,
    )
    lbuf_rd_ack = Port(
        port_name="lbuf_rd_ack", port_dir=PortDir.OUTPUT, module_name="Buffer"
    )
    lbuf_wr_rsq = Port(
        port_name="lbuf_wr_rsq",
        port_dir=PortDir.INPUT,
        module_name="Buffer",
        back_pressure=True,
    )
    local_rd_rsq = Port(
        port_name="local_rd_rsq", port_dir=PortDir.INPUT, module_name="LocalBuffer"
    )
    local_rd_ack = Port(
        port_name="local_rd_ack", port_dir=PortDir.OUTPUT, module_name="LocalBuffer"
    )
    local_wr_rsq = Port(
        port_name="local_wr_rsq", port_dir=PortDir.INPUT, module_name="LocalBuffer"
    )
    cw_wr_rsq = Port(
        port_name="cwbuf_wr_rsq", port_dir=PortDir.INPUT, module_name="CWBuffer"
    )

    # Create Port objects
    ports = [
        top_state,
        if_lbuf_rd_addr,
        of_lbuf_wr_addr,
        if_local_wr_addr,
        if_local_rd_addr,
        cw_wr_addr,
        fs_din,
        fs_dout,
        quant_fp_din,
        quant_scale_din,
        quant_int_dout,
        lbuf_rd_rsq,
        lbuf_rd_ack,
        lbuf_wr_rsq,
        local_rd_rsq,
        local_rd_ack,
        local_wr_rsq,
        cw_wr_rsq,
    ]

    intra_edges = [
        (top_state, if_lbuf_rd_addr),
        (top_state, of_lbuf_wr_addr),
        (top_state, if_local_wr_addr),
        (top_state, if_local_rd_addr),
        (top_state, cw_wr_addr),
        (fs_din, fs_dout),
        (quant_fp_din, quant_int_dout),
        (quant_scale_din, quant_int_dout),
        (lbuf_rd_rsq, lbuf_rd_ack),
        (local_rd_rsq, local_rd_ack),
    ]

    inter_edges = {
        "S1 wo Pipeline": [
            (if_lbuf_rd_addr, lbuf_rd_rsq),
            (if_local_wr_addr, local_wr_rsq),
            (lbuf_rd_ack, local_wr_rsq),
            (lbuf_rd_ack, fs_din),
            (fs_dout, cw_wr_rsq),
            (fs_dout, quant_scale_din),
        ],
        "S2 wo Pipeline": [
            (fs_dout, quant_scale_din),
            (if_local_rd_addr, local_rd_rsq),
            (local_rd_ack, quant_fp_din),
            (of_lbuf_wr_addr, lbuf_wr_rsq),
            (quant_int_dout, lbuf_wr_rsq),
        ],
        "S3 wo Pipeline": [(fs_dout, cw_wr_rsq), (cw_wr_addr, cw_wr_rsq)],
        "S1 w Pipeline": [
            (if_local_rd_addr, local_rd_rsq),
            (local_rd_ack, fs_din),
            (fs_dout, cw_wr_rsq),
            (fs_dout, quant_scale_din),
        ],
        "S2 w Pipeline": [
            (fs_dout, quant_scale_din),
            (if_local_rd_addr, local_rd_rsq),
            (local_rd_ack, quant_fp_din),
            (of_lbuf_wr_addr, lbuf_wr_rsq),
            (quant_int_dout, lbuf_wr_rsq),
        ],
        "S3 w Pipeline": [(fs_dout, cw_wr_rsq), (cw_wr_addr, cw_wr_rsq)],
    }

    for name, edges in inter_edges.items():
        # Create a sample directed graph with Ports
        G = nx.DiGraph()
        # Add nodes
        for port in ports:
            G.add_node(port)

        G.add_edges_from(intra_edges + edges)

        output_dir = Path("output")
        output_dir.mkdir(parents=True, exist_ok=True)
        file_name = f"{name}.png"
        vis_channel_graph(G, output_dir / file_name, title=name)
