"""
CPDA (Cluster-based Private Data Aggregation) teaching simulator
Based on He et al., IEEE INFOCOM 2007, "PDA: Privacy-Preserving Data
Aggregation in Wireless Sensor Networks".

This is an educational, three-node, single-cluster simulation. Fernet is used
to protect the pairwise messages in transit; the CPDA privacy mechanism itself
is polynomial customization and interpolation, not homomorphic encryption.
"""
import secrets
import time
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from cryptography.fernet import Fernet, InvalidToken

st.set_page_config(page_title="CPDA Sensor Network Simulator", page_icon="🔐", layout="wide")

st.title("🔐 CPDA: Privacy-Preserving Data Aggregation")
st.caption("Three-node cluster demonstration based on He et al. (IEEE INFOCOM 2007)")

with st.expander("Protocol at a glance", expanded=True):
    st.markdown(
        """
        **Cluster-based Private Data Aggregation (CPDA)** uses polynomial
        customization to let a cluster leader recover a cluster sum without
        receiving the individual sensor readings in plaintext.

        Each node \(i\), holding private reading \(d_i\), creates a quadratic
        polynomial \(p_i(t)=d_i+r_{1,i}t+r_{2,i}t^2\). The nodes evaluate their
        polynomials at three distinct public seeds \(x,y,z\), exchange the
        off-diagonal evaluations over pairwise protected links, and assemble
        three values. The leader solves a 3×3 Vandermonde system; the constant
        coefficient is the sum of the three readings.
        """
    )

st.sidebar.header("Simulation configuration")
st.sidebar.info("The cluster contains exactly three sensors: A (leader), B and C (members).")
seed_min = st.sidebar.number_input("Minimum public seed", min_value=1, max_value=10000, value=2, step=1)
seed_max = st.sidebar.number_input("Maximum public seed", min_value=3, max_value=100000, value=11, step=1)
random_bound = st.sidebar.number_input("Random coefficient upper bound", min_value=10, max_value=1000000, value=500, step=10)
decimals = st.sidebar.slider("Sensor reading precision (decimal places)", 0, 3, 1)
show_details = st.sidebar.checkbox("Show protocol-level intermediate values", value=True)

if seed_max <= seed_min + 1:
    st.sidebar.error("Maximum seed must be at least two greater than minimum seed.")

st.subheader("1. Sensor readings")
c1, c2, c3 = st.columns(3)
with c1:
    a = st.number_input("Sensor A reading", value=24.0, step=0.5, format="%.3f")
with c2:
    b = st.number_input("Sensor B reading", value=31.0, step=0.5, format="%.3f")
with c3:
    c = st.number_input("Sensor C reading", value=18.0, step=0.5, format="%.3f")

readings = {"A": float(a), "B": float(b), "C": float(c)}
nodes = ["A", "B", "C"]
st.caption("Readings are illustrative sensor measurements. In a real WSN, these originate at the sensor hardware.")

st.subheader("Network topology: three-node CPDA cluster")
st.markdown(
    "Node **A** is the cluster leader; **B** and **C** are member sensors. "
    "The dashed links indicate the pairwise protected communication channels used "
    "for polynomial-evaluation exchange."
)

# Triangle layout makes all three pairwise links visible.
positions = {"A": (0.0, 1.0), "B": (-0.9, -0.55), "C": (0.9, -0.55)}
edge_pairs = [("A", "B"), ("A", "C"), ("B", "C")]
edge_x, edge_y = [], []
for src, dst in edge_pairs:
    x0, y0 = positions[src]
    x1, y1 = positions[dst]
    edge_x.extend([x0, x1, None])
    edge_y.extend([y0, y1, None])

network_fig = go.Figure()
network_fig.add_trace(go.Scatter(
    x=edge_x, y=edge_y, mode="lines",
    line=dict(width=2, color="#7B8794", dash="dash"),
    hoverinfo="none", name="Pairwise protected link"
))
node_x = [positions[n][0] for n in nodes]
node_y = [positions[n][1] for n in nodes]
node_text = [
    f"Sensor {n}<br>Role: {'Cluster leader' if n == 'A' else 'Cluster member'}<br>Reading: {readings[n]:g}"
    for n in nodes
]
network_fig.add_trace(go.Scatter(
    x=node_x, y=node_y, mode="markers+text",
    marker=dict(
        size=[58, 48, 48],
        color=["#F4B942", "#2D8CBE", "#2D8CBE"],
        line=dict(width=2, color="#243447")
    ),
    text=["A · Leader", "B · Member", "C · Member"],
    textposition="bottom center",
    hovertext=node_text, hoverinfo="text",
    name="Sensor nodes"
))
network_fig.add_annotation(
    x=0, y=0.05, text="One CPDA cluster", showarrow=False,
    font=dict(size=13, color="#64748b")
)
network_fig.update_layout(
    height=390, margin=dict(l=20, r=20, t=20, b=35),
    xaxis=dict(visible=False, range=[-1.45, 1.45]),
    yaxis=dict(visible=False, range=[-1.0, 1.35], scaleanchor="x", scaleratio=1),
    showlegend=False, plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)"
)
st.plotly_chart(network_fig, use_container_width=True, config={"displayModeBar": False})

topology_cols = st.columns(3)
for col, node in zip(topology_cols, nodes):
    with col:
        role = "Cluster leader" if node == "A" else "Cluster member"
        st.metric(f"Sensor {node}", f"{readings[node]:g}", role)
st.caption("Each undirected pair has a pairwise key. Each direction carries one encrypted evaluation, giving six directed messages per run.")

st.subheader("2. Execute CPDA")
st.markdown(
    """
    The demo uses one cluster with A as its leader. Public seeds are distinct.
    Random polynomial coefficients are generated afresh for each run.
    """
)
default_seeds = [2, 5, 9]
seed_values = st.columns(3)
seeds = []
for idx, node in enumerate(nodes):
    with seed_values[idx]:
        s = st.number_input(f"Public seed for {node}", min_value=1, max_value=100000,
                            value=default_seeds[idx], step=1, key=f"seed_{node}")
        seeds.append(int(s))

valid = len(set(seeds)) == 3 and all(x != 0 for x in seeds)
if not valid:
    st.error("CPDA requires three distinct, non-zero public seeds. Change the seed values.")

run = st.button("▶ Run CPDA aggregation", type="primary", disabled=not valid, use_container_width=True)

def generate_coeff(bound: int) -> Tuple[int, int]:
    # Non-zero private random coefficients for the quadratic polynomial.
    return secrets.randbelow(bound - 1) + 1, secrets.randbelow(bound - 1) + 1

def make_pairwise_fernet() -> Dict[Tuple[str, str], Fernet]:
    """Generate one symmetric key per undirected node pair for this run."""
    keys = {}
    for i, j in [("A", "B"), ("A", "C"), ("B", "C")]:
        keys[(i, j)] = Fernet(Fernet.generate_key())
    return keys

def pair_key(keys, src: str, dst: str) -> Fernet:
    return keys[tuple(sorted((src, dst)))]

def evaluate(d: float, r1: float, r2: float, x: float) -> float:
    return d + r1 * x + r2 * (x ** 2)

def execute_cpda(readings: Dict[str, float], seeds: List[int], bound: int):
    # Each sensor creates a private quadratic polynomial; only its owner knows r1/r2.
    coeffs = {node: generate_coeff(bound) for node in nodes}
    # evals[owner][seed-index] = p_owner(seed)
    evals = {
        owner: [evaluate(readings[owner], coeffs[owner][0], coeffs[owner][1], x) for x in seeds]
        for owner in nodes
    }

    # Simulate six encrypted off-diagonal transmissions. Each receiver decrypts
    # only the values addressed to it, using the pairwise key shared with sender.
    pair_keys = make_pairwise_fernet()
    received = {receiver: {} for receiver in nodes}
    packet_log = []
    for owner in nodes:
        for receiver_index, receiver in enumerate(nodes):
            if receiver == owner:
                continue
            plaintext = repr(float(evals[owner][receiver_index])).encode("utf-8")
            cipher = pair_key(pair_keys, owner, receiver).encrypt(plaintext)
            # Receiver-side decryption: the ciphertext is not broadcast in plaintext.
            recovered = float(pair_key(pair_keys, owner, receiver).decrypt(cipher).decode("utf-8"))
            received[receiver][owner] = recovered
            packet_log.append({
                "Sender": owner, "Receiver": receiver, "Payload": "Encrypted polynomial evaluation",
                "Ciphertext bytes": len(cipher), "Status": "Authenticated decryption successful"
            })

    # Each node assembles one value: its own evaluation plus evaluations from
    # the other two owners, all evaluated at that node's associated seed.
    assembled = {}
    for receiver_index, receiver in enumerate(nodes):
        total = evals[receiver][receiver_index]
        for owner in nodes:
            if owner != receiver:
                total += received[receiver][owner]
        assembled[receiver] = total

    # Leader A reconstructs the constant term from three assembled values.
    G = np.array([[1.0, float(x), float(x) ** 2] for x in seeds], dtype=float)
    F = np.array([assembled[n] for n in nodes], dtype=float)
    U = np.linalg.solve(G, F)
    recovered_sum = float(U[0])
    actual_sum = float(sum(readings.values()))
    return {
        "coeffs": coeffs, "evals": evals, "received": received,
        "assembled": assembled, "G": G, "F": F, "U": U,
        "recovered_sum": recovered_sum, "actual_sum": actual_sum,
        "packets": packet_log, "keys": pair_keys
    }

if run:
    result = execute_cpda(readings, seeds, int(random_bound))
    st.session_state["cpda_result"] = result
    st.session_state["cpda_readings"] = readings.copy()
    st.session_state["cpda_seeds"] = seeds.copy()

if "cpda_result" in st.session_state:
    result = st.session_state["cpda_result"]
    prior_readings = st.session_state["cpda_readings"]
    prior_seeds = st.session_state["cpda_seeds"]
    st.subheader("3. Aggregation result")
    m1, m2, m3 = st.columns(3)
    m1.metric("CPDA recovered SUM", f"{result['recovered_sum']:.{decimals}f}")
    m2.metric("Direct SUM (verification)", f"{result['actual_sum']:.{decimals}f}")
    error = abs(result["recovered_sum"] - result["actual_sum"])
    m3.metric("Absolute numerical error", f"{error:.3e}")
    if error < 1e-7 * max(1.0, abs(result["actual_sum"])):
        st.success("The CPDA reconstruction matches the true sum within floating-point tolerance.")
    else:
        st.warning("Numerical discrepancy detected. Try smaller seeds or readings.")

    st.subheader("4. Protocol execution trace")
    stages = [
        ("Phase 1 — Cluster setup", "A is designated cluster leader; B and C join the same three-node cluster."),
        ("Phase 2 — Public seeds", f"All nodes use the distinct public seeds x={prior_seeds[0]}, y={prior_seeds[1]}, z={prior_seeds[2]}."),
        ("Phase 3 — Polynomial customization", "Each node generates two private random coefficients and evaluates its polynomial at all three seeds."),
        ("Phase 4 — Pairwise protected exchange", "Each node sends its two off-diagonal evaluations to the other nodes using pairwise authenticated encryption."),
        ("Phase 5 — Local assembly", "Each node adds the three evaluations associated with its own seed to produce F_A, F_B or F_C."),
        ("Phase 6 — Leader reconstruction", "A solves the Vandermonde linear system and extracts the constant term, which equals the cluster SUM."),
        ("Phase 7 — Sink forwarding", "The cluster leader forwards the aggregate SUM to the query server/base station.")
    ]
    for title, detail in stages:
        with st.expander(title, expanded=show_details):
            st.write(detail)

    st.markdown("**Assembled values**")
    assembled_df = pd.DataFrame({
        "Node / seed": nodes,
        "Public seed": prior_seeds,
        "Assembled value": [result["assembled"][n] for n in nodes]
    })
    st.dataframe(assembled_df, use_container_width=True, hide_index=True)

    if show_details:
        st.markdown("**Private polynomial coefficients (owner-only simulation view)**")
        st.warning("These coefficients are shown only for teaching/debugging. In the protocol, each node keeps its own coefficients private.")
        coeff_df = pd.DataFrame([
            {"Node": n, "Private r1": result["coeffs"][n][0], "Private r2": result["coeffs"][n][1]}
            for n in nodes
        ])
        st.dataframe(coeff_df, use_container_width=True, hide_index=True)

        st.markdown("**Polynomial evaluations by owner and public seed**")
        eval_df = pd.DataFrame(
            {f"At seed {prior_seeds[j]}": [result["evals"][owner][j] for owner in nodes] for j in range(3)},
            index=[f"Owner {n}" for n in nodes]
        )
        st.dataframe(eval_df, use_container_width=True)

        st.markdown("**Vandermonde system solved by cluster leader A**")
        st.latex(r"U=G^{-1}F,\quad G=\begin{bmatrix}1&x&x^2\\1&y&y^2\\1&z&z^2\end{bmatrix}")
        st.dataframe(pd.DataFrame(result["G"], columns=["1", "seed", "seed²"]), use_container_width=True)
        st.write("F =", np.array2string(result["F"], precision=5))
        st.write("U = [cluster SUM, combined r1, combined r2] =", np.array2string(result["U"], precision=8))

    st.markdown("**Encrypted message exchange (six directed messages)**")
    st.dataframe(pd.DataFrame(result["packets"]), use_container_width=True, hide_index=True)
    st.caption("The Fernet ciphertexts are generated and decrypted in memory; raw ciphertext is not displayed or persisted.")

    st.subheader("5. Baseline comparison")
    baseline = pd.DataFrame([
        {"Method": "Plain TAG-style aggregation (illustrative)", "Individual readings sent in plaintext": 3,
         "Encrypted peer-to-peer messages in cluster": 0, "Aggregate exact": "Yes"},
        {"Method": "CPDA three-node cluster", "Individual readings sent in plaintext": 0,
         "Encrypted peer-to-peer messages in cluster": 6, "Aggregate exact": "Yes (no packet loss)"}
    ])
    st.dataframe(baseline, use_container_width=True, hide_index=True)
    st.caption("This is a conceptual message-count comparison for this three-node demonstration, not a reproduced benchmark from the paper.")

    csv = pd.DataFrame([
        {"Node": n, "Reading (private input)": prior_readings[n],
         "Seed": prior_seeds[i], "Assembled value": result["assembled"][n]}
        for i, n in enumerate(nodes)
    ]).to_csv(index=False).encode("utf-8")
    st.download_button("⬇ Download run summary (CSV)", data=csv,
                       file_name="cpda_three_node_run.csv", mime="text/csv")

st.divider()
st.subheader("6. Assumptions, limitations and security interpretation")
st.markdown(
    """
    - **Faithful core:** The quadratic polynomial customization, three distinct
      seeds, pairwise protected exchange, local assembly, and recovery of the
      constant term follow the three-member CPDA example in He et al.
    - **Fixed cluster:** For clarity, this app starts with one preconfigured
      cluster (A is leader; B and C are members). It does not simulate the
      distributed HELLO/JOIN election, probabilistic leader selection, or
      cluster merging.
    - **Transport security:** Fernet provides authenticated symmetric
      encryption for this runnable demonstration. The paper assumes pairwise
      shared keys and does not prescribe Fernet; production WSN key
      pre-distribution and key establishment are outside this app.
    - **Threat model:** The demonstration does not model radio eavesdropping,
      compromised nodes, packet loss, collusion, routing attacks, or physical
      sensor compromise. In a three-node cluster, the paper's collusion
      discussion is especially important: if the other two nodes collude and
      disclose the relevant customized values, a target node's reading may be
      exposed. Larger clusters improve the stated collusion threshold.
    - **Numerics:** The paper presents the algebraic construction; this app
      uses floating-point arithmetic for flexible sensor readings. Very large
      seeds/readings can cause numerical conditioning problems.
    - **Scope:** This is a teaching/simulation artifact, not a certified
      cryptographic implementation or a deployment-ready WSN protocol.
    """
)
st.markdown(
    """
    **Reference:** W. He, X. Liu, H. Nguyen, K. Nahrstedt, and T. Abdelzaher,
    “PDA: Privacy-Preserving Data Aggregation in Wireless Sensor Networks,”
    *Proceedings of IEEE INFOCOM 2007*, pp. 2045–2053,
    DOI: [10.1109/INFCOM.2007.237](https://doi.org/10.1109/INFCOM.2007.237).
    """
)
