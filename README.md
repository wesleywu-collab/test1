# Protein Insights Dashboard

A lightweight Streamlit dashboard that lets you enter a protein or gene name, automatically fetch the closest UniProtKB entry, and report:

- UniProt accession number
- Molecular weight (Daltons)
- Count of annotated disulfide bonds
- An interactive 3D structure viewer (py3Dmol) using the first available PDB entry

## Getting started

1. Install dependencies (ideally inside a virtual environment):
   ```bash
   pip install -r requirements.txt
   ```
2. Launch the dashboard:
   ```bash
   streamlit run app.py
   ```
3. Open the URL Streamlit prints (default http://localhost:8501) and submit a protein keyword, gene symbol, or UniProt accession.

## Notes

- Structure rendering depends on the UniProt entry having at least one PDB cross-reference. If none are available, the app will explain why the viewer is missing.
- UniProt rate limits may apply; if you search repeatedly too quickly, you might see temporary HTTP 429 errors.
