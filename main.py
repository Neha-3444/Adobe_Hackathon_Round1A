import os
import json
from pdf_processor import extract_outline # Import the renamed function

def process_pdfs(input_dir, output_dir):
    """
    Processes all PDF files in the input directory, extracts their outlines,
    and saves the outlines as JSON files in the output directory.
    """
    os.makedirs(output_dir, exist_ok=True) # Ensure output directory exists

    for filename in os.listdir(input_dir):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(input_dir, filename)
            json_filename = filename.replace(".pdf", ".json")
            output_json_path = os.path.join(output_dir, json_filename)

            print(f"Processing {filename}...")
            try:
                outline_data = extract_outline(pdf_path)
                with open(output_json_path, 'w', encoding='utf-8') as f:
                    json.dump(outline_data, f, indent=2, ensure_ascii=False)
                print(f"Successfully processed {filename}. Output saved to {output_json_path}")
            except Exception as e:
                print(f"Error processing {filename}: {e}")

if __name__ == "__main__":
    INPUT_DIR = "/app/input"
    OUTPUT_DIR = "/app/output"
    process_pdfs(INPUT_DIR, OUTPUT_DIR)