from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from io import BytesIO
from datetime import datetime

def generate_receipt_pdf(payment_data: dict) -> BytesIO:
    """Generate a professional PDF receipt"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1e40af'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#1e40af'),
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )
    
    normal_style = styles["Normal"]
    
    # Title
    title = Paragraph("GREENWOOD SOCIETY", title_style)
    elements.append(title)
    
    subtitle = Paragraph("Payment Receipt", styles['Heading2'])
    elements.append(subtitle)
    elements.append(Spacer(1, 20))
    
    # Receipt details
    receipt_number = f"Receipt No: {payment_data['id'][:8].upper()}"
    receipt_date = f"Date: {payment_data['payment_date'].strftime('%B %d, %Y')}"
    
    receipt_info = f"""
    <para align=center>
    <b>{receipt_number}</b><br/>
    {receipt_date}
    </para>
    """
    elements.append(Paragraph(receipt_info, normal_style))
    elements.append(Spacer(1, 30))
    
    # Customer Information
    elements.append(Paragraph("Received From:", heading_style))
    customer_data = [
        ['Name:', payment_data['user_name']],
        ['Phone:', payment_data['user_phone']],
    ]
    
    customer_table = Table(customer_data, colWidths=[2*inch, 4*inch])
    customer_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#374151')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(customer_table)
    elements.append(Spacer(1, 20))
    
    # Payment Details
    elements.append(Paragraph("Payment Details:", heading_style))
    
    payment_details = [
        ['Description', 'Amount'],
        [payment_data['description'], f"₹ {payment_data['amount']:.2f}"],
    ]
    
    payment_table = Table(payment_details, colWidths=[4*inch, 2*inch])
    payment_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('FONTSIZE', (0, 1), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(payment_table)
    elements.append(Spacer(1, 10))
    
    # Total
    total_data = [
        ['Total Amount Paid:', f"₹ {payment_data['amount']:.2f}"],
    ]
    
    total_table = Table(total_data, colWidths=[4*inch, 2*inch])
    total_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 13),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1e40af')),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(total_table)
    elements.append(Spacer(1, 30))
    
    # Status
    status_text = f"""
    <para align=center>
    <b>Payment Status: <font color='green'>{payment_data['status']}</font></b>
    </para>
    """
    elements.append(Paragraph(status_text, normal_style))
    elements.append(Spacer(1, 40))
    
    # Footer
    footer_text = """
    <para align=center>
    <font size=9 color='#6b7280'>
    This is a computer-generated receipt and does not require a signature.<br/>
    For any queries, please contact the society office.<br/>
    <b>Greenwood Society</b> | 123 Park Avenue | Phone: +91-9876543210
    </font>
    </para>
    """
    elements.append(Paragraph(footer_text, normal_style))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer
