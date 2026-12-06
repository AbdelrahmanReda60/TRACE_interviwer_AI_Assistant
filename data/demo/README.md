# Synthetic demo data (fictional)

Everything in this folder is **fictional** and was written for the TRACE coursework.
None of it describes a real person.

| Path | What it is | Used by |
|---|---|---|
| `cvs/*.txt` | The six synthetic CVs (C-01 to C-06) as plain-text files | You: upload them in step 2 to try the upload flow |
| `cvs/C-04_…_SYNTHETIC.pdf` | C-04 as a 2-page, text-based PDF | You: shows page-number citations |
| `cvs/C-05_…_SYNTHETIC.docx` | C-05 as a Word document with heading styles | You: shows paragraph + heading citations |
| `reference_labels.json` | Hand-written expected results for C-01 to C-06 (formerly the lookup table inside `backend/fallbacks.py`) | **Automated tests only** |

`reference_labels.json` is never returned by the API, never shown as AI output and never used
to evaluate uploaded CVs. The in-app demo (**Load synthetic demo**) loads C-01, C-02 and C-06
from `data/synthetic_data.json` and analyses them live through the same path as uploaded files.
