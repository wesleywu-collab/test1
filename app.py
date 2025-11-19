"""Protein dashboard Streamlit app."""
from __future__ import annotations

from typing import Dict, List, Optional

import py3Dmol
import requests
import streamlit as st
from streamlit.components.v1 import html

UNIPROT_SEARCH_URL = "https://rest.uniprot.org/uniprotkb/search"
UNIPROT_ENTRY_URL = "https://rest.uniprot.org/uniprotkb/{accession}.json"
PDB_DOWNLOAD_URL = "https://files.rcsb.org/download/{pdb_id}.pdb"

st.set_page_config(
    page_title="Protein Insights Dashboard",
    page_icon="🧬",
    layout="wide",
)


def _get_recommended_name(entry: Dict) -> Optional[str]:
    desc = entry.get("proteinDescription") or {}
    recommended = desc.get("recommendedName") or {}
    fullname = recommended.get("fullName") or {}
    return fullname.get("value")


@st.cache_data(show_spinner=False)
def fetch_uniprot_summary(query: str) -> Optional[Dict]:
    params = {
        "query": query,
        "format": "json",
        "size": 1,
        "fields": "accession,protein_name,organism_name,mass,xref_pdb",
    }
    response = requests.get(UNIPROT_SEARCH_URL, params=params, timeout=15)
    response.raise_for_status()
    payload = response.json()
    results = payload.get("results", [])
    if not results:
        return None

    entry = results[0]
    pdb_ids: List[str] = [
        ref["id"]
        for ref in entry.get("uniProtKBCrossReferences", [])
        if ref.get("database") == "PDB"
    ]

    summary = {
        "accession": entry.get("primaryAccession"),
        "protein_name": _get_recommended_name(entry),
        "organism": (entry.get("organism") or {}).get("scientificName"),
        "mass": (entry.get("sequence") or {}).get("molWeight"),
        "pdb_ids": pdb_ids,
    }
    return summary


@st.cache_data(show_spinner=False)
def fetch_disulfide_count(accession: str) -> Optional[int]:
    response = requests.get(UNIPROT_ENTRY_URL.format(accession=accession), timeout=15)
    response.raise_for_status()
    entry = response.json()
    features = entry.get("features", [])
    return sum(1 for feature in features if feature.get("type") == "Disulfide bond")


@st.cache_data(show_spinner=False)
def fetch_pdb_structure(pdb_id: str) -> str:
    response = requests.get(
        PDB_DOWNLOAD_URL.format(pdb_id=pdb_id.upper()),
        timeout=15,
    )
    response.raise_for_status()
    return response.text


def render_structure_viewer(pdb_id: str) -> None:
    try:
        pdb_block = fetch_pdb_structure(pdb_id)
    except requests.HTTPError as exc:  # pragma: no cover - Streamlit UI only
        st.error(f"Unable to download PDB entry {pdb_id}: {exc}")
        return
    except requests.RequestException as exc:  # pragma: no cover - Streamlit UI only
        st.error(f"Network issue while downloading PDB entry {pdb_id}: {exc}")
        return

    view = py3Dmol.view(width=700, height=500)
    view.addModel(pdb_block, "pdb")
    view.setStyle({"cartoon": {"color": "spectrum"}})
    view.addSurface(py3Dmol.VDW, {"opacity": 0.15, "color": "white"})
    view.zoomTo()
    html(view._make_html(), height=520, width=720)


st.title("Protein Insights Dashboard")
st.caption("Search UniProt to retrieve basic protein analytics and structures.")

with st.form("protein-form"):
    query = st.text_input(
        "Protein, gene, or UniProt accession",
        placeholder="e.g. insulin, EGFR, P01308",
    )
    submitted = st.form_submit_button("Find protein")

if submitted:
    if not query.strip():
        st.warning("Please enter a protein keyword or accession.")
    else:
        with st.spinner("Querying UniProt..."):
            try:
                summary = fetch_uniprot_summary(query.strip())
            except requests.HTTPError as exc:
                st.error(f"UniProt responded with an error: {exc}")
                summary = None
            except requests.RequestException as exc:
                st.error(f"Network issue while contacting UniProt: {exc}")
                summary = None

        if not summary:
            st.info("No UniProt entries matched that query. Try a different name or accession.")
        else:
            accession = summary["accession"]
            disulfide_count = None
            if accession:
                try:
                    disulfide_count = fetch_disulfide_count(accession)
                except requests.HTTPError as exc:
                    st.warning(f"Could not fetch detailed features for {accession}: {exc}")
                except requests.RequestException as exc:
                    st.warning(
                        f"Network issue prevented retrieving features for {accession}: {exc}"
                    )

            info_cols = st.columns(3)
            info_cols[0].metric("UniProt accession", accession or "–")
            mass_display = f"{summary['mass']:,} Da" if summary.get("mass") else "–"
            info_cols[1].metric("Molecular weight", mass_display)
            disulfide_display = (
                str(disulfide_count)
                if disulfide_count is not None
                else "Not available"
            )
            info_cols[2].metric("Disulfide bonds", disulfide_display)

            st.subheader("Protein details")
            st.write(
                f"**Name:** {summary['protein_name'] or 'Not listed'}  \
**Organism:** {summary['organism'] or 'Not listed'}"
            )

            pdb_ids = summary["pdb_ids"]
            if pdb_ids:
                st.subheader("Interactive structure")
                selected_idx = 0
                if len(pdb_ids) > 1:
                    selected_id = st.selectbox(
                        "Available PDB entries",
                        options=pdb_ids,
                        index=0,
                        help="Choose which experimental structure to render",
                    )
                else:
                    selected_id = pdb_ids[0]
                    st.markdown(f"Using PDB entry `{selected_id}`")

                render_structure_viewer(selected_id)
            else:
                st.info(
                    "This UniProt entry does not list any PDB structures, so an interactive"
                    " view is not available."
                )
else:
    st.info("Submit a query above to load a protein summary and structure.")
