from fpdf import FPDF
import datetime

class PDFReport(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 15)
        self.cell(0, 10, 'Stock Prediction Report', border=0, align='C', ln=1)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def generate_pdf(data: dict, chart_image_path: str = None) -> str:
    pdf = PDFReport()
    pdf.add_page()
    
    # Title & Info
    pdf.set_font("helvetica", "B", 16)
    pdf.cell(0, 10, f"Ticker: {data['ticker']} ({data.get('company_name', '')}) - {datetime.date.today().strftime('%Y-%m-%d')}", ln=1)
    
    # Sector
    pdf.set_font("helvetica", "I", 12)
    pdf.cell(0, 8, f"Sector: {data.get('sector', 'N/A')}", ln=1)
    pdf.ln(5)
    
    # Add Chart Image if provided
    if chart_image_path:
        # X: 10, Y: current Y, width: 190 (fits on A4)
        pdf.image(chart_image_path, x=10, y=pdf.get_y(), w=190)
        # Move Y down below the image (assuming height ~95 based on aspect ratio 800x400)
        pdf.set_y(pdf.get_y() + 100)
        pdf.ln(5)

    # Current Price
    pdf.set_font("helvetica", "", 12)
    pdf.cell(0, 10, f"Current Price: ${data['current_price']:.2f}", ln=1)
    
    # Verdict
    pdf.cell(0, 10, f"Verdict: {data['verdict']}", ln=1)
    
    # Confidence
    pdf.cell(0, 10, f"Confidence: {data['confidence'] * 100:.1f}%", ln=1)
    
    # T+5 Range
    pdf.cell(0, 10, f"T+5 Predicted Range: ${data['t5_low']:.2f} to ${data['t5_high']:.2f}", ln=1)
    pdf.ln(5)
    
    # Key Evidence / Indicators
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Top 3 Technical Indicators Driving The Result:", ln=1)
    pdf.set_font("helvetica", "", 12)
    for i, ind in enumerate(data['top_features'], 1):
        pdf.cell(0, 8, f"{i}. {ind}", ln=1)
    pdf.ln(5)
    
    # Probabilities
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Likelihood of Price Range Motions:", ln=1)
    pdf.set_font("helvetica", "", 12)
    for key, prob in data['probs'].items():
        pdf.cell(0, 8, f"{key}: {prob * 100:.1f}%", ln=1)
        
    # Save
    file_path = f"report_{data['ticker']}.pdf"
    pdf.output(file_path)
    return file_path
