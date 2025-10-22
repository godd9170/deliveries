"""
PDF export module for delivery routes
"""

from typing import List, Dict, Any, Optional
import logging
from datetime import datetime
from pathlib import Path
from orders_client import Order
import html
import re

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import (
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer,
        PageBreak,
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
except ImportError:
    raise ImportError(
        "reportlab is required for PDF generation. Install with: pip install reportlab"
    )

logger = logging.getLogger(__name__)


class PDFGenerator:
    """Generate PDF files with optimized delivery routes"""

    def __init__(self, output_dir: str = "./"):
        """
        Initialize PDF generator

        Args:
            output_dir: Directory to save PDF files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Initialize styles
        self.styles = getSampleStyleSheet()

        # Custom styles
        self.title_style = ParagraphStyle(
            "CustomTitle",
            parent=self.styles["Heading1"],
            fontSize=18,
            spaceAfter=20,
            alignment=TA_CENTER,
        )

        self.heading_style = ParagraphStyle(
            "CustomHeading",
            parent=self.styles["Heading2"],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.darkblue,
        )

        self.compact_style = ParagraphStyle(
            "Compact", parent=self.styles["Normal"], fontSize=9, spaceAfter=4
        )

    def generate_delivery_pdf(
        self,
        optimized_orders: List[Order],
        filename: Optional[str] = None,
        optimization_info: Optional[Dict[str, Any]] = None,
        title: Optional[str] = None,
    ) -> str:
        """
        Generate PDF file with compact delivery route information

        Args:
            optimized_orders: List of orders in optimal delivery sequence
            filename: Custom filename (optional)
            optimization_info: Information about route optimization
            title: Full title text to display on the PDF

        Returns:
            Path to generated PDF file
        """
        if not optimized_orders:
            logger.warning("No orders provided for PDF generation")
            return ""

        # Generate filename if not provided
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"delivery_route_{timestamp}.pdf"

        # Ensure .pdf extension
        if not filename.endswith(".pdf"):
            filename += ".pdf"

        filepath = self.output_dir / filename

        try:
            # Create PDF document
            doc = SimpleDocTemplate(
                str(filepath),
                pagesize=letter,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18,
            )

            story = []

            # Title
            title_text = title if title else "CFC Delivery Route"
            title_paragraph = Paragraph(title_text, self.title_style)
            story.append(title_paragraph)
            story.append(Spacer(1, 12))

            # Delivery sequence section
            story.append(Paragraph("Delivery Sequence", self.heading_style))

            # Create compact delivery table
            delivery_data = [["#", "Customer", "Order ID", "Address", "Notes"]]

            for i, order in enumerate(optimized_orders, 1):
                # Use full text with Paragraph wrapping for proper display
                customer_name = Paragraph(order.display_name, self.compact_style)
                address = Paragraph(order.address, self.compact_style)
                notes = Paragraph(
                    self._clean_html_text(order.customer_notes), self.compact_style
                )
                delivery_data.append(
                    [str(i), customer_name, order.order_id, address, notes]
                )

            delivery_table = Table(
                delivery_data,
                colWidths=[
                    0.4 * inch,
                    1.5 * inch,
                    1 * inch,
                    2.2 * inch,
                    1.8 * inch,
                    0.8 * inch,
                ],
            )
            delivery_table.setStyle(
                TableStyle(
                    [
                        # Header style
                        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 10),
                        # Data rows
                        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                        ("FONTSIZE", (0, 1), (-1, -1), 8),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.lightgrey],
                        ),
                        # Borders and padding
                        ("GRID", (0, 0), (-1, -1), 1, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                        # Allow variable row heights
                        ("ROWHEIGHTS", (0, 1), (-1, -1), None),
                    ]
                )
            )

            story.append(delivery_table)
            story.append(Spacer(1, 20))

            # Force order details to next page
            story.append(PageBreak())

            # Order summaries section
            story.append(Paragraph("Order Details", self.heading_style))

            summary_data = [["Stop", "Customer", "Order Summary"]]

            for i, order in enumerate(optimized_orders, 1):
                # Get order items grouped by vendor
                vendors_items = order.get_order_items_by_vendor()
                if vendors_items:
                    # Format with vendor headers and bulleted items
                    vendor_sections = []
                    for vendor_name, items in vendors_items.items():
                        # Bold vendor name header
                        vendor_header = f"<b>{self._clean_html_text(vendor_name)}</b>"
                        # Bulleted items for this vendor
                        formatted_items = [
                            f"• {self._clean_html_text(item)}" for item in items
                        ]
                        vendor_section = (
                            vendor_header + "<br/>" + "<br/>".join(formatted_items)
                        )
                        vendor_sections.append(vendor_section)

                    order_summary = "<br/><br/>".join(vendor_sections)
                else:
                    order_summary = "No items listed"

                # Format customer info with display name and phone on separate lines
                customer_info = order.display_name
                if order.phone:
                    customer_info += f"<br/>{order.phone}"

                summary_data.append(
                    [
                        str(i),
                        Paragraph(customer_info, self.compact_style),
                        Paragraph(order_summary, self.compact_style),
                    ]
                )

            # Use full page width for the table
            page_width = letter[0] - 144  # Account for margins (72 points each side)
            available_width = page_width - 0.5 * inch  # Subtract stop number column
            summary_table = Table(
                summary_data,
                colWidths=[
                    0.5 * inch,
                    available_width * 0.3,  # Customer column
                    available_width * 0.7,  # Order Summary column
                ],
            )
            summary_table.setStyle(
                TableStyle(
                    [
                        # Header style
                        ("BACKGROUND", (0, 0), (-1, 0), colors.darkgreen),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 10),
                        # Data rows
                        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                        ("FONTSIZE", (0, 1), (-1, -1), 8),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.lightgrey],
                        ),
                        # Borders and padding
                        ("GRID", (0, 0), (-1, -1), 1, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                        # Allow variable row heights
                        ("ROWHEIGHTS", (0, 1), (-1, -1), None),
                    ]
                )
            )

            story.append(summary_table)

            # Footer note
            story.append(Spacer(1, 20))
            footer_text = (
                "Generated by Delivery Route Optimizer - For operational use only"
            )
            footer = Paragraph(footer_text, self.compact_style)
            story.append(footer)

            # Build PDF
            doc.build(story)

            logger.info(f"PDF file generated successfully: {filepath}")
            logger.info(
                f"Generated delivery route PDF for {len(optimized_orders)} orders"
            )

            if optimization_info:
                logger.info(
                    f"Total route distance: {optimization_info.get('total_distance_km', 0):.2f} km"
                )

            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating PDF file: {str(e)}")
            raise

    def _clean_html_text(self, text: str) -> str:
        """Convert HTML text to plain text for PDF display"""
        if not text:
            return ""

        text = str(text)

        # Decode HTML entities
        text = html.unescape(text)

        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", text)

        # Clean up extra whitespace
        text = re.sub(r"\s+", " ", text)
        text = text.strip()

        return text

    def generate_detailed_pdf(
        self,
        optimized_orders: List[Order],
        optimization_info: Dict[str, Any],
        filename: Optional[str] = None,
    ) -> str:
        """
        Generate a detailed PDF report with full order information

        Args:
            optimized_orders: List of orders in optimal sequence
            optimization_info: Route optimization information
            filename: Custom filename (optional)

        Returns:
            Path to generated PDF file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"detailed_delivery_report_{timestamp}.pdf"

        if not filename.endswith(".pdf"):
            filename += ".pdf"

        filepath = self.output_dir / filename

        try:
            doc = SimpleDocTemplate(
                str(filepath),
                pagesize=letter,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18,
            )

            story = []

            # Title
            title = Paragraph("Detailed Delivery Route Report", self.title_style)
            story.append(title)
            story.append(Spacer(1, 12))

            # Summary section
            story.append(Paragraph("Route Summary", self.heading_style))

            summary_text = f"""
            <b>Total Orders:</b> {len(optimized_orders)}<br/>
            <b>Total Distance:</b> {optimization_info.get('total_distance_km', 0):.2f} km<br/>
            <b>Algorithm Used:</b> {optimization_info.get('algorithm_used', 'N/A')}<br/>
            <b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>
            """

            if optimization_info.get("starting_location"):
                lat, lng = optimization_info["starting_location"]
                summary_text += f"<b>Depot Location:</b> {lat:.4f}, {lng:.4f}<br/>"

            summary = Paragraph(summary_text, self.styles["Normal"])
            story.append(summary)
            story.append(Spacer(1, 20))

            # Detailed order information
            story.append(Paragraph("Detailed Order Information", self.heading_style))

            for i, order in enumerate(optimized_orders, 1):
                # Order header
                order_header = Paragraph(
                    f"<b>Stop {i}: {order.display_name}</b>", self.styles["Heading3"]
                )
                story.append(order_header)

                # Order details table
                order_details = [
                    ["Order ID:", order.order_id],
                    ["Customer:", order.customer_name],
                    ["Company:", order.company or "N/A"],
                    ["Email:", order.customer_email or "N/A"],
                    ["Address:", order.address],
                    [
                        "Notes:",
                        Paragraph(
                            self._clean_html_text(order.customer_notes) or "None",
                            self.styles["Normal"],
                        ),
                    ],
                    ["Order Total:", f"${order.total:.2f}" if order.total else "N/A"],
                    [
                        "Items:",
                        Paragraph(
                            self._clean_html_text(order.get_order_summary())
                            or "No items listed",
                            self.styles["Normal"],
                        ),
                    ],
                    ["Coordinates:", f"{order.latitude:.4f}, {order.longitude:.4f}"],
                ]

                details_table = Table(order_details, colWidths=[1.5 * inch, 4 * inch])
                details_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
                            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                            ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                            ("FONTSIZE", (0, 0), (-1, -1), 9),
                            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("GRID", (0, 0), (-1, -1), 1, colors.black),
                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                            ("TOPPADDING", (0, 0), (-1, -1), 8),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                            # Allow variable row heights
                            ("ROWHEIGHTS", (0, 0), (-1, -1), None),
                        ]
                    )
                )

                story.append(details_table)
                story.append(Spacer(1, 12))

            # Build PDF
            doc.build(story)

            logger.info(f"Detailed PDF report generated: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating detailed PDF report: {str(e)}")
            raise
