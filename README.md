# CPDA Three-Node Streamlit Simulator

An educational Streamlit implementation of the **Cluster-based Private Data
Aggregation (CPDA)** scheme described by He et al. in the IEEE INFOCOM 2007
paper *PDA: Privacy-Preserving Data Aggregation in Wireless Sensor Networks*.

## Application Preview

<p align="center">
  <img src="https://github.com/JaydipSen/Privacy_Preserving_Data_Aggregation_Scheme/raw/main/images/1_image.jpg"
       alt="CPDA Three-Node Network Simulation Lab"
       width="900">
</p>


## Features

- Three sensor nodes: A (cluster leader), B and C (cluster members).
- Interactive Plotly network-topology visualization showing the three nodes and all pairwise protected links.
- User-defined sensor readings and three distinct public seeds.
- Per-node quadratic polynomial customization:
  \(p_i(t)=d_i+r_{1,i}t+r_{2,i}t^2\).
- Six directed, pairwise protected exchanges of off-diagonal polynomial
  evaluations using Fernet authenticated symmetric encryption.
- Local assembly of \(F_A,F_B,F_C\).
- Vandermonde-system reconstruction at node A; the constant coefficient is
  the exact cluster sum (subject to floating-point tolerance).
- Protocol trace, intermediate-value inspection, baseline comparison, and
  CSV export.

## Run locally

Python 3.10 or later is recommended.

```bash
# Windows PowerShell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

On macOS/Linux, activate with:

```bash
source .venv/bin/activate
```

Then open the local URL printed by Streamlit (usually
`http://localhost:8501`).

## CPDA calculation

For three nodes with private readings \(a,b,c\), each node creates a
quadratic polynomial. For example:

\[
p_A(t)=a+r_{1,A}t+r_{2,A}t^2.
\]

At three distinct non-zero public seeds \(x,y,z\), the nodes exchange
off-diagonal evaluations using pairwise authenticated encryption. Each node
assembles one value:

\[
F_x=(a+b+c)+R_1x+R_2x^2,
\]

and analogously for \(F_y,F_z\), where \(R_1\) and \(R_2\) are sums of the
nodes' random coefficients. The leader solves:

\[
\begin{bmatrix}1&x&x^2\\1&y&y^2\\1&z&z^2\end{bmatrix}
\begin{bmatrix}a+b+c\\R_1\\R_2\end{bmatrix}
=
\begin{bmatrix}F_x\\F_y\\F_z\end{bmatrix}.
\]

The first element of the solution is the cluster sum.

## Important modelling choices and limitations

1. **Single fixed cluster:** This implementation uses exactly one cluster of
   three nodes and preassigns A as leader. It implements the paper's
   three-member polynomial aggregation example, but not the distributed
   HELLO/JOIN cluster-formation procedure, random leader election, cluster
   merging, or multi-hop aggregation tree.
2. **Pairwise cryptography:** The paper assumes pairwise shared keys. This app
   creates temporary pairwise Fernet keys for each run to demonstrate
   confidentiality and message authentication. Fernet is a simulation choice,
   not a cryptographic primitive specified by CPDA.
3. **No full WSN threat simulation:** Radio behaviour, key pre-distribution,
   packet loss, collusion, compromised nodes, routing, and energy consumption
   are not simulated. Three nodes are the minimum cluster size discussed in
   the paper; collusion of the two non-target nodes is a material limitation.
4. **Floating-point arithmetic:** The app uses NumPy floating-point linear
   algebra rather than a finite-field implementation. Use moderate seed
   magnitudes to avoid numerical conditioning problems.
5. **Educational use only:** Do not deploy this as a production security
   protocol. It is not independently audited or certified.

## Files

- `app.py` — Streamlit application and CPDA simulation.
- `requirements.txt` — Python dependencies, including Plotly for the network visualization.
- `README.md` — setup and implementation notes.
- `CPDA_App_Functionality_Guide.docx` — detailed user and technical guide.

## Primary reference

W. He, X. Liu, H. Nguyen, K. Nahrstedt, and T. Abdelzaher,
“PDA: Privacy-Preserving Data Aggregation in Wireless Sensor Networks,”
*Proceedings of the 26th IEEE International Conference on Computer
Communications (IEEE INFOCOM)*, 2007, pp. 2045–2053.
https://doi.org/10.1109/INFCOM.2007.237

The paper proposes two schemes: Cluster-based Private Data Aggregation
(CPDA) and Slice-Mix-AggRegaTe (SMART). This application implements CPDA,
not SMART.
