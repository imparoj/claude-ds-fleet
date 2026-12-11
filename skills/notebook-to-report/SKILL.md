---
name: notebook-to-report
description: Turn an exploratory Jupyter notebook, script or analysis session into a clean, reproducible report. Use when the user says turn this notebook into a report, clean up my analysis, write this up, make this reproducible, or shares a messy .ipynb or analysis script and wants something a colleague can read and rerun. Restructures around the question and findings, removes dead ends, and verifies it runs top to bottom.
---

# Notebook to report

Exploration order is not reading order. Rebuild the document around what the reader needs.

0. Run `python scripts/nbcheck.py notebook.ipynb` first: it flags out-of-order or never-run cells, unseeded randomness, `train_test_split` without `random_state`, absolute paths, inline `pip install`, and saved error outputs. These are the usual reasons a notebook does not rerun.
1. **Read the whole notebook** and list the question, the data sources, the transformations, and the results that survive. Note what was tried and dropped; keep a one-line "approaches ruled out" only if a reader would otherwise retry it.
2. **Structure**: title and one-sentence question, key findings (3 bullets with numbers), data and method, results with one figure per claim, limitations, next steps. Findings come first; code supports them.
3. **Clean the code**: one setup cell with imports and constants, load data once, move repeated logic into functions, fix seeds, replace absolute paths with parameters, delete dead cells and debug prints. Do not change any computation that affects a result.
4. **Figures**: title states the takeaway, axes labeled with units, no more than one message per chart.
5. **Verify**: restart the kernel and run all top to bottom (`jupyter nbconvert --to notebook --execute`). Confirm the headline numbers match the original. If a number changes, say which and why.
6. **Export** to the format asked (HTML or PDF via nbconvert, or markdown), and list pinned package versions.

Report what you removed or changed in a short changelog so the author can check nothing important went missing.
