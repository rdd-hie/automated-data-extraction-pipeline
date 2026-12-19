from reportlab.pdfgen import canvas

def create_sample_pdf(path="data_raw/sample_catalog.pdf"):
    c = canvas.Canvas(path)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, 780, "SUPPLIER INVENTORY REPORT - Q4")
    
    c.setFont("Helvetica", 11)
    lines = [
        "Item: Clean Code | Price: $42.50 | Rating: 5 | Status: In stock",
        "Item: Designing Data-Intensive Applications | Price: $55.00 | Rating: 5 | Status: In stock",
        "Item:   Python Crash Course   | Price: $34.99 | Rating: 4 | Status: In stock",
        "Item: Corrupted Row Missing Price | Price: INVALID | Rating: 3 | Status: Out of stock",
        "Item: Pragmatic Programmer | Price: $48.75 | Rating: 5 | Status: In stock",
    ]
    
    y = 740
    for line in lines:
        c.drawString(50, y, line)
        y -= 25
        
    c.save()
    print(f"Generated sample PDF at {path}")

if __name__ == "__main__":
    create_sample_pdf()
