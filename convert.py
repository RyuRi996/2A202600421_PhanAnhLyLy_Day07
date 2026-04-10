import pymupdf4llm
from pathlib import Path

pdf_dir = Path("pdf")
data_dir = Path("data")
data_dir.mkdir(exist_ok=True)

# Process all PDF files
pdf_files = list(pdf_dir.glob("*.pdf"))
print(f"Found {len(pdf_files)} PDF files. Converting to Markdown...")

for p in pdf_files:
    print(f" Converting {p.name} ...")
    try:
        md_text = pymupdf4llm.to_markdown(str(p))
        
        # Categorize metadata based on filename prefixes
        cat = "General"
        if "GDL" in p.name: 
            cat = "Guideline"
        elif "POL" in p.name: 
            cat = "Policy"
        elif "FW" in p.name: 
            cat = "Framework"
        elif "Code-of-Conduct" in p.name: 
            cat = "Policy"
            
        md_content = f"---\nsource: {p.name}\ncategory: {cat}\n---\n\n{md_text}"
        
        out_path = data_dir / f"{p.stem}.md"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        print(f"  -> Saved to {out_path.name}")
    except Exception as e:
        print(f"  [!] Error processing {p.name}: {e}")

print("All conversions finished!")
