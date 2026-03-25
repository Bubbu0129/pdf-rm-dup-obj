import fitz
import sys
import os
import argparse

spatial_tolerance = 0
recurrence_error = 0

def redact(input_path, output_path, first_page, last_page):
    doc = fitz.open(input_path)
    total_pages = len(doc)
    
    first_idx = max(0, first_page - 1)
    last_idx = total_pages if last_page is None else min(total_pages, last_page)
    
    scan_range = range(first_idx, last_idx)
    num_pages_scanned = len(scan_range)
    
    if num_pages_scanned <= 1:
        print("Error: The scan range must include at least 2 pages.")
        sys.exit(1)

    spatial_hash_map = {}
    print(f"Scanning pages {first_idx + 1} to {last_idx} for recurring elements...")
    
    for page_num in scan_range:
        page = doc[page_num]
        elements = page.get_text("blocks") 
        page_unique_bboxes = set()
        
        for block in elements:
            rect = fitz.Rect(block[:4])
            page_unique_bboxes.add(hash_rect(rect, spatial_tolerance))
            
        for bbox in page_unique_bboxes:
            spatial_hash_map[bbox] = spatial_hash_map.get(bbox, 0) + 1

    recurring_bboxes = [
        bbox for bbox, count in spatial_hash_map.items() 
        if count >= num_pages_scanned - recurrence_error 
    ]

    num_objects = len(recurring_bboxes)
    if not recurring_bboxes:
        print("No recurring objects found in the specified range.")
        sys.exit(0)
    
    preview_path = "/tmp/preview.pdf"
    preview_doc = fitz.open()
    
    sample_page = doc[first_idx]
    page_rect = sample_page.rect
    
    for bbox in recurring_bboxes:
        rect = fitz.Rect(bbox)
        new_page = preview_doc.new_page(width=page_rect.width, height=page_rect.height)
        new_page.show_pdf_page(rect, doc, first_idx, clip=rect)
        
    summary_page = preview_doc.new_page(width=page_rect.width, height=page_rect.height)
    for bbox in recurring_bboxes:
        rect = fitz.Rect(bbox)
        summary_page.show_pdf_page(rect, doc, first_idx, clip=rect)        

    preview_doc.save(preview_path)
    preview_doc.close()
    
    abs_preview_path = os.path.abspath(preview_path)
    print(f"Found {num_objects} recurring object(s). Preview at file://{abs_preview_path}")
    print(f"\t Pages 1 to {num_objects}: Individual recurring objects.")
    print(f"\t Last page ({num_objects + 1}): All objects combined.")
    print()

    print("Enter object indices to redact (comma-separated).")
    print(f"Enter '0' to select ALL objects. Return to skip.")
    
    choice = input("Objects to redact: ").strip()
    
    approved_bboxes = []
    if choice:
        try:
            indices = [int(x.strip()) for x in choice.split(',')]
            
            if 0 in indices or (num_objects + 1) in indices:
                print("Selecting ALL recurring objects for redaction.")
                approved_bboxes = [fitz.Rect(bbox) for bbox in recurring_bboxes]
            else:
                for idx in indices:
                    zero_idx = idx - 1
                    if 0 <= zero_idx < num_objects:
                        approved_bboxes.append(fitz.Rect(recurring_bboxes[zero_idx]))
                    else:
                        print(f"Warning: Index {idx} is out of bounds and ignored.")
        except ValueError:
            print("Invalid input format. Exiting without changes.")
            if os.path.exists(preview_path): os.remove(preview_path)
            sys.exit(1)

    if not approved_bboxes:
        print("\nNo valid objects selected. Exiting without modifying.")
        if os.path.exists(preview_path): os.remove(preview_path)
        sys.exit(0)

    print()
    '''
    print("Applying redactions to range...")
    for idx in scan_range:
        page = doc[idx]
        for rect in approved_bboxes:
            page.add_redact_annot(rect)
        page.apply_redactions()
    '''

    print("Applying redactions to document...")
    for page in doc:
        for rect in approved_bboxes:
            page.add_redact_annot(rect)
        page.apply_redactions()
        
    doc.save(output_path, garbage=3, deflate=True)
    print(f"Clean document compiled and saved to {output_path}")
    
    if os.path.exists(preview_path): os.remove(preview_path)

def hash_rect(rect, tolerance):
    # Tolerance dictates decimal precision. 0 rounds to nearest int.
    return (
        round(rect.x0, tolerance),
        round(rect.y0, tolerance),
        round(rect.x1, tolerance),
        round(rect.y1, tolerance)
    )

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Visually identify and remove recurring PDF elements.")
    parser.add_argument("input_file", type=str, help="Path to the input PDF")
    parser.add_argument("output_file", type=str, help="Path to output cleaned PDF")
    parser.add_argument("-f", "--first", type=int, default=1, 
                        help="First page to scan for recurrences")
    parser.add_argument("-l", "--last", type=int, default=None, 
                        help="Last page to scan for recurrences")
    
    args = parser.parse_args()
    redact(args.input_file, args.output_file, args.first, args.last)

