from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.shared import Inches, Pt
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
DOCX = ROOT / "reports" / "AI_News_Chatbot_Complete_Technical_Report.docx"
PDF = ROOT / "reports" / "AI_News_Chatbot_Complete_Technical_Report.pdf"


def main() -> None:
    pages = [(p.extract_text() or "") for p in PdfReader(str(PDF)).pages]

    def find_page(needle: str, *, last: bool = False) -> int:
        matches = [number for number, text in enumerate(pages, 1) if needle in text]
        if matches:
            return matches[-1] if last else matches[0]
        raise ValueError(f"Could not find index target in rendered PDF: {needle}")

    contents = {
        "Executive summary": "The project is a deployed React and FastAPI news application",
        "1 Introduction": "1. Introduction",
        "2 Project context and requirements": "2. Project context and requirements",
        "3 System design and research background": "3. System design and research background",
        "4 Dataset and machine-learning methodology": "4. Dataset and machine-learning methodology",
        "5 Machine-learning experiments and results": "5. Machine-learning experiments and results",
        "6 News ingestion, retrieval, and chatbot": "6. News ingestion, retrieval, and chatbot",
        "7 Software implementation and data model": "7. Software implementation and data model",
        "8 Testing, deployment, and production verification": (
            "8. Testing, deployment, and production verification"
        ),
        "9 Discussion and contributions": "9. Discussion and contributions",
        "10 Conclusion and recommendations": "10. Conclusion and recommendations",
        "References": "References\n[1]",
        "Appendix A — Complete ML evaluation metrics": (
            "Appendix A — Complete ML evaluation metrics"
        ),
        "Appendix B — Confusion matrices and classification reports": (
            "Appendix B — Confusion matrices and classification reports"
        ),
        "Appendix C — Selected model configuration and metadata": (
            "Appendix C — Selected model configuration and metadata"
        ),
        "Appendix D — Database schema dictionary": "Appendix D — Database schema dictionary",
        "Appendix E — API endpoint summary": "Appendix E — API endpoint summary",
        "Appendix F — System diagram collection": "Appendix F — System diagram collection",
        "Appendix G — Actual software testing results": (
            "Appendix G — Actual software testing results"
        ),
        "Appendix H — Deployment evidence": "Appendix H — Deployment evidence",
        "Appendix I — Selected UI screenshots": "Appendix I — Selected UI screenshots",
        "Appendix J — Reproducibility instructions": "Appendix J — Reproducibility instructions",
    }
    doc = Document(str(DOCX))
    updated = 0
    for para in doc.paragraphs:
        base = re.sub(r"\t\d+$", "", para.text)
        if para.style.name.startswith("List Bullet") and base in contents:
            page = find_page(contents[base], last=base.startswith("Appendix "))
            para.clear()
            para.paragraph_format.tab_stops.add_tab_stop(Inches(6.9), WD_TAB_ALIGNMENT.RIGHT)
            para.add_run(base)
            para.add_run(f"\t{page}")
            updated += 1

    if not doc.tables:
        raise ValueError("Front-matter figure/table register was not found")
    register = next((t for t in doc.tables if t.cell(0, 0).text.startswith("Figures")), None)
    if register is None:
        raise ValueError("Front-matter figure/table register was not found")
    figure_entries = [
        "1 System architecture",
        "2 Use case model",
        "3 Dataset category and length distributions",
        "4 ML pipeline",
        "5 Accuracy comparison",
        "6 Macro precision",
        "7 Macro recall",
        "8 F1 comparison",
        "9 LinearSVC confusion matrix",
        "10 Random Forest confusion matrix",
        "11 Per-class performance",
        "12 Training time",
        "13 Inference time",
        "14 Model size",
        "15 Ingestion activity",
        "16 Ingestion and SVM sequence",
        "17 RAG pipeline",
        "18 Retrieval comparison",
        "19 Chat activity",
        "20 RAG chat sequence",
        "21 Citation validation sequence",
        "22 Conversation history sequence",
        "23 Application components",
        "24 Database ERD",
        "25 Cloud deployment",
        "Appendix F diagrams F-1 through F-19",
        "Appendix I production screenshots I-1 through I-8",
    ]
    table_entries = [
        "1 Evidence interpretation guide",
        "2 Executive decision summary",
        "3 Stakeholder actors and boundaries",
        "4 Functional requirements",
        "5 Nonfunctional requirements",
        "6 Use case specifications",
        "7 Acceptance and evidence matrix",
        "8 Architecture tradeoffs",
        "9 Dataset cleaning and partitions",
        "10 Held-out model comparison",
        "11 Class-level classifier performance",
        "12 API endpoint inventory",
        "13 Database schema dictionary",
        "14 Current test strategy and results",
        "15 Deployment identity and limits",
        "16 Proposal ambitions and implementation",
        "17 Appendix A ML metrics",
        "18 Linear SVM confusion counts",
        "19 Linear SVM classification report",
        "20 Random Forest confusion counts",
        "21 Random Forest classification report",
        "22 Selected model metadata",
        "23 Database schema reference",
        "24 API endpoint summary",
        "25 Actual software test results",
        "26 Deployment evidence and boundaries",
    ]

    def set_cell_entries(cell, expected: list[str], page_for_entry) -> None:
        for para in cell.paragraphs[1:]:
            base = re.sub(r"\t\d+$", "", para.text)
            if base not in expected:
                continue
            para.clear()
            para.paragraph_format.tab_stops.add_tab_stop(Inches(3.05), WD_TAB_ALIGNMENT.RIGHT)
            run = para.add_run(base)
            run.font.size = Pt(7.7)
            run = para.add_run(f"\t{page_for_entry(base)}")
            run.font.size = Pt(7.7)

    def figure_page(entry: str) -> int:
        if entry.startswith("Appendix F"):
            return find_page("Appendix F — System diagram collection", last=True)
        if entry.startswith("Appendix I"):
            return find_page("Appendix I — Selected UI screenshots", last=True)
        number = int(entry.split(" ", 1)[0])
        return find_page(f"Figure {number}.")

    def table_page(entry: str) -> int:
        number = int(entry.split(" ", 1)[0])
        return find_page(f"Table {number}.")

    set_cell_entries(register.cell(0, 0), figure_entries, figure_page)
    set_cell_entries(register.cell(0, 1), table_entries, table_page)
    doc.save(DOCX)
    print(
        f"Updated {updated} contents entries, {len(figure_entries)} figure entries, and "
        f"{len(table_entries)} table entries from {PDF.name}."
    )


if __name__ == "__main__":
    main()
