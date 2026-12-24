"""Minimal startup UI for Laptop Support Copilot."""

import streamlit as st

from state import SupportState
import ontology


def main() -> None:
    st.title("Laptop Support Copilot")

    state: SupportState = {
        "messages": [],
        "probe_count": 0,
    }

    st.success("Shared state loaded successfully.")
    st.success(f"Support module loaded: {ontology.__name__}")

    st.write("Probe count:", state["probe_count"])
    st.info("Application is running in foundation mode.")


if __name__ == "__main__":
    main()

    