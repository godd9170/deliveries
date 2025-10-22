"""
CSV output module for delivery routes
"""

import pandas as pd
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime
from pathlib import Path
from orders_client import Order

logger = logging.getLogger(__name__)


class CSVGenerator:
    """Generate CSV files with optimized delivery routes"""

    def __init__(self, output_dir: str = "./"):
        """
        Initialize CSV generator

        Args:
            output_dir: Directory to save CSV files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def generate_delivery_csv(
        self,
        optimized_orders: List[Order],
        filename: Optional[str] = None,
        optimization_info: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Generate CSV file with delivery route information

        Args:
            optimized_orders: List of orders in optimal delivery sequence
            filename: Custom filename (optional)
            optimization_info: Information about route optimization

        Returns:
            Path to generated CSV file
        """
        if not optimized_orders:
            logger.warning("No orders provided for CSV generation")
            return ""

        # Generate filename if not provided
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"delivery_route_{timestamp}.csv"

        # Ensure .csv extension
        if not filename.endswith(".csv"):
            filename += ".csv"

        filepath = self.output_dir / filename

        # Prepare data for CSV
        csv_data = []

        for i, order in enumerate(optimized_orders, 1):
            row = {
                "delivery_order": i,
                "order_id": order.order_id,
                "customer_name": order.customer_name,
                "customer_email": order.customer_email,
                "company": order.company,
                "display_name": order.display_name,
                "address": order.address,
                "customer_notes": order.customer_notes,
                "fulfillment_date": order.fulfillment_date,
                "status": order.status,
                "total": order.total,
                "order_summary": order.get_order_summary(),
                "latitude": order.latitude,
                "longitude": order.longitude,
            }
            csv_data.append(row)

        # Create DataFrame
        df = pd.DataFrame(csv_data)

        # Add metadata header if optimization info is provided
        if optimization_info:
            # Create metadata rows
            metadata_rows = []
            metadata_rows.append(
                {
                    "delivery_order": "ROUTE_INFO",
                    "order_id": f"Algorithm: {optimization_info.get('algorithm_used', 'N/A')}",
                    "customer_name": f"Total Distance: {optimization_info.get('total_distance_km', 0):.2f} km",
                    "customer_email": f"Orders: {optimization_info.get('num_orders', 0)}",
                    "company": "",
                    "display_name": "",
                    "address": f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    "customer_notes": "",
                    "fulfillment_date": "",
                    "status": "",
                    "total": "",
                    "order_summary": "",
                    "latitude": "",
                    "longitude": "",
                }
            )

            if optimization_info.get("starting_location"):
                lat, lng = optimization_info["starting_location"]
                metadata_rows.append(
                    {
                        "delivery_order": "DEPOT_LOCATION",
                        "order_id": "DEPOT",
                        "customer_name": "Starting/Ending Point",
                        "customer_email": "",
                        "company": "",
                        "display_name": "Starting/Ending Point",
                        "address": f"Depot Location",
                        "customer_notes": "Return to this location after deliveries",
                        "fulfillment_date": "",
                        "status": "",
                        "total": "",
                        "order_summary": "",
                        "latitude": lat,
                        "longitude": lng,
                    }
                )

            # Add empty separator row
            metadata_rows.append({col: "" for col in df.columns})

            # Add header row
            metadata_rows.append(
                {
                    "delivery_order": "DELIVERY_ORDER",
                    "order_id": "ORDER_ID",
                    "customer_name": "CUSTOMER_NAME",
                    "customer_email": "CUSTOMER_EMAIL",
                    "company": "COMPANY",
                    "display_name": "DISPLAY_NAME",
                    "address": "ADDRESS",
                    "customer_notes": "CUSTOMER_NOTES",
                    "fulfillment_date": "FULFILLMENT_DATE",
                    "status": "STATUS",
                    "total": "TOTAL",
                    "order_summary": "ORDER_SUMMARY",
                    "latitude": "LATITUDE",
                    "longitude": "LONGITUDE",
                }
            )

            # Combine metadata and data
            metadata_df = pd.DataFrame(metadata_rows)
            final_df = pd.concat([metadata_df, df], ignore_index=True)
        else:
            final_df = df

        # Save to CSV
        try:
            final_df.to_csv(filepath, index=False)
            logger.info(f"CSV file generated successfully: {filepath}")

            # Log summary
            logger.info(f"Generated delivery route for {len(optimized_orders)} orders")
            if optimization_info:
                logger.info(
                    f"Total route distance: {optimization_info.get('total_distance_km', 0):.2f} km"
                )

            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating CSV file: {str(e)}")
            raise

    def generate_summary_report(
        self,
        optimized_orders: List[Order],
        optimization_info: Dict[str, Any],
        filename: Optional[str] = None,
    ) -> str:
        """
        Generate a detailed summary report of the delivery route

        Args:
            optimized_orders: List of orders in optimal sequence
            optimization_info: Route optimization information
            filename: Custom filename (optional)

        Returns:
            Path to generated report file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"delivery_report_{timestamp}.csv"

        if not filename.endswith(".csv"):
            filename += ".csv"

        filepath = self.output_dir / filename

        # Prepare detailed report data
        report_data = []

        # Add summary information
        report_data.append(
            {
                "section": "SUMMARY",
                "item": "Total Orders",
                "value": len(optimized_orders),
                "details": "",
            }
        )

        report_data.append(
            {
                "section": "SUMMARY",
                "item": "Total Distance",
                "value": f"{optimization_info.get('total_distance_km', 0):.2f} km",
                "details": "",
            }
        )

        report_data.append(
            {
                "section": "SUMMARY",
                "item": "Algorithm Used",
                "value": optimization_info.get("algorithm_used", "N/A"),
                "details": "",
            }
        )

        report_data.append(
            {
                "section": "SUMMARY",
                "item": "Generated At",
                "value": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "details": "",
            }
        )

        # Add empty row
        report_data.append({"section": "", "item": "", "value": "", "details": ""})

        # Add delivery sequence
        for i, order in enumerate(optimized_orders, 1):
            report_data.append(
                {
                    "section": "DELIVERY_SEQUENCE",
                    "item": f"Stop {i}",
                    "value": order.display_name,
                    "details": f"Order: {order.order_id} | Address: {order.address} | Total: ${order.total}",
                }
            )

        # Create DataFrame and save
        df = pd.DataFrame(report_data)

        try:
            df.to_csv(filepath, index=False)
            logger.info(f"Summary report generated: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating summary report: {str(e)}")
            raise

    def validate_csv_output(self, filepath: str) -> bool:
        """
        Validate the generated CSV file

        Args:
            filepath: Path to CSV file to validate

        Returns:
            True if valid, False otherwise
        """
        try:
            df = pd.read_csv(filepath)

            # Check required columns exist
            required_columns = [
                "customer_name",
                "order_id",
                "address",
                "company",
                "display_name",
            ]

            # Find the actual data rows (skip metadata if present)
            data_start_idx = 0
            for i, row in df.iterrows():
                if (
                    row["delivery_order"] == "DELIVERY_ORDER"
                    or str(row["delivery_order"]).isdigit()
                ):
                    data_start_idx = (
                        i + 1 if row["delivery_order"] == "DELIVERY_ORDER" else i
                    )
                    break

            if data_start_idx > 0:
                data_df = df.iloc[data_start_idx:].copy()
            else:
                data_df = df

            # Validate data
            if len(data_df) == 0:
                logger.error("No delivery data found in CSV")
                return False

            # Check for required data
            for col in required_columns:
                if col not in data_df.columns:
                    logger.error(f"Missing required column: {col}")
                    return False

                if data_df[col].isna().all():
                    logger.error(f"Column {col} has no valid data")
                    return False

            logger.info(
                f"CSV validation successful: {len(data_df)} delivery records found"
            )
            return True

        except Exception as e:
            logger.error(f"CSV validation error: {str(e)}")
            return False
