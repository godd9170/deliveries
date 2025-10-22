#!/usr/bin/env python3
"""
Delivery Route Optimizer

A command-line application that:
1. Authenticates with an API using username/password
2. Fetches orders filtered by fulfillment date
3. Optimizes delivery routes using TSP algorithms
4. Generates CSV output with optimal delivery sequence

Usage:
    python delivery_optimizer.py --date 2025-10-22
    python delivery_optimizer.py --date 2025-10-22 --format pdf
    python delivery_optimizer.py --date 2025-10-22 --depot-lat 40.7589 --depot-lng -73.9851 --format both
    python delivery_optimizer.py --start-date 2025-10-22 --end-date 2025-10-24 --format pdf-detailed
"""

import argparse
import logging
import os
import sys
from datetime import datetime, date
from typing import Tuple, Optional
from dotenv import load_dotenv

# Import our modules
from auth import APIAuthenticator
from orders_client import OrdersAPIClient, Order
from route_optimizer import RouteOptimizer
from csv_generator import CSVGenerator
from pdf_generator import PDFGenerator


def setup_logging(log_level: str = "INFO") -> None:
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("delivery_optimizer.log"),
        ],
    )


def load_configuration() -> dict:
    """Load configuration from environment variables"""
    load_dotenv()

    config = {
        "api_base_url": os.getenv("API_BASE_URL"),
        "api_username": os.getenv("API_USERNAME"),
        "api_password": os.getenv("API_PASSWORD"),
        "output_file": os.getenv("OUTPUT_FILE", "delivery_routes.csv"),
    }

    # Validate required configuration
    required_fields = ["api_base_url", "api_username", "api_password"]
    missing_fields = [field for field in required_fields if not config[field]]

    if missing_fields:
        raise ValueError(f"Missing required configuration: {', '.join(missing_fields)}")

    return config


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Optimize delivery routes for orders",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --date 2025-10-22
  %(prog)s --date 2025-10-22 --format pdf
  %(prog)s --date 2025-10-22 --depot-lat 40.7589 --depot-lng -73.9851 --format both
  %(prog)s --start-date 2025-10-22 --end-date 2025-10-24 --format pdf-detailed
  %(prog)s --date 2025-10-22 --algorithm nearest_neighbor --format pdf
        """,
    )

    # Date options (mutually exclusive) - not required in demo mode
    date_group = parser.add_mutually_exclusive_group(required=False)
    date_group.add_argument(
        "--date", type=str, help="Single fulfillment date (YYYY-MM-DD)"
    )
    date_group.add_argument(
        "--start-date", type=str, help="Start date for date range (YYYY-MM-DD)"
    )

    parser.add_argument(
        "--end-date",
        type=str,
        help="End date for date range (YYYY-MM-DD, required with --start-date)",
    )

    # Depot location (optional)
    parser.add_argument(
        "--depot-lat", type=float, help="Depot latitude (starting/ending point)"
    )
    parser.add_argument(
        "--depot-lng", type=float, help="Depot longitude (starting/ending point)"
    )

    # Algorithm selection
    parser.add_argument(
        "--algorithm",
        type=str,
        choices=["auto", "brute_force", "nearest_neighbor", "2opt"],
        default="auto",
        help="Route optimization algorithm (default: auto)",
    )

    # Output options
    parser.add_argument("--output", type=str, help="Output CSV filename (optional)")
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./out",
        help="Output directory for output files (default: current directory)",
    )

    # Export format options
    parser.add_argument(
        "--format",
        type=str,
        choices=["csv", "pdf", "pdf-detailed", "both"],
        default="pdf",
        help="Output format: csv, pdf (compact), pdf-detailed, or both (default: pdf)",
    )
    parser.add_argument(
        "--pdf-filename", type=str, help="Custom PDF filename (optional)"
    )

    # Demo mode
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run in demo mode with sample data (no API required)",
    )

    # Other options
    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)",
    )

    args = parser.parse_args()

    # Validate date range arguments
    if args.start_date and not args.end_date:
        parser.error("--end-date is required when using --start-date")

    # Validate depot coordinates
    if (args.depot_lat is not None) != (args.depot_lng is not None):
        parser.error("Both --depot-lat and --depot-lng must be provided together")

    return args


def parse_date(date_str: str) -> date:
    """Parse date string to date object"""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError as e:
        raise ValueError(
            f"Invalid date format '{date_str}'. Use YYYY-MM-DD format."
        ) from e


def create_sample_orders():
    """Create sample orders for demo mode"""
    sample_data = [
        {
            "id": "ORD-001",
            "customer": {
                "first_name": "Alice",
                "last_name": "Johnson",
                "email": "alice@example.com",
                "company": "Tech Corp",
            },
            "fulfillment": {
                "instructions": "Leave package at front door",
                "fulfillment_date": "2025-10-22",
                "shipping_address": {
                    "formatted_address": "123 Main St, New York, NY 10001",
                    "latitude": "40.7589",
                    "longitude": "-73.9851",
                },
            },
            "status": "pending",
            "total": 125.50,
            "order_entries": [
                {
                    "product_name": "Laptop Stand",
                    "unit_quantity": 1,
                    "package_name": "Box",
                },
                {
                    "product_name": "Wireless Mouse",
                    "unit_quantity": 2,
                    "package_name": "Small Package",
                },
            ],
        },
        {
            "id": "ORD-002",
            "customer": {
                "first_name": "Bob",
                "last_name": "Smith",
                "email": "bob@example.com",
            },
            "fulfillment": {
                "instructions": "Ring doorbell twice, apartment 4B",
                "fulfillment_date": "2025-10-22",
                "shipping_address": {
                    "formatted_address": "456 Oak Avenue, Brooklyn, NY 11201",
                    "latitude": "40.6892",
                    "longitude": "-73.9442",
                },
            },
            "status": "pending",
            "total": 89.99,
            "order_entries": [
                {
                    "product_name": "Office Chair",
                    "unit_quantity": 1,
                    "package_name": "Large Box",
                }
            ],
        },
        {
            "id": "ORD-003",
            "customer": {
                "first_name": "Carol",
                "last_name": "Davis",
                "email": "carol@example.com",
                "company": "Design Studio",
            },
            "fulfillment": {
                "instructions": "Call customer on arrival - fragile items",
                "fulfillment_date": "2025-10-22",
                "shipping_address": {
                    "formatted_address": "789 Pine Street, Queens, NY 11354",
                    "latitude": "40.7614",
                    "longitude": "-73.8370",
                },
            },
            "status": "pending",
            "total": 234.75,
            "order_entries": [
                {
                    "product_name": "Graphics Tablet",
                    "unit_quantity": 1,
                    "package_name": "Box",
                },
                {
                    "product_name": "Stylus Set",
                    "unit_quantity": 3,
                    "package_name": "Small Package",
                },
            ],
        },
        {
            "id": "ORD-004",
            "customer": {
                "first_name": "David",
                "last_name": "Wilson",
                "email": "david@business.com",
                "company": "Wilson Industries",
            },
            "fulfillment": {
                "instructions": "Business delivery - ask for receiving department",
                "fulfillment_date": "2025-10-22",
                "shipping_address": {
                    "formatted_address": "321 Business Blvd, Manhattan, NY 10018",
                    "latitude": "40.7505",
                    "longitude": "-73.9934",
                },
            },
            "status": "pending",
            "total": 1456.00,
            "order_entries": [
                {
                    "product_name": "Server Equipment",
                    "unit_quantity": 1,
                    "package_name": "Large Crate",
                },
                {
                    "product_name": "Network Cables",
                    "unit_quantity": 10,
                    "package_name": "Box",
                },
            ],
        },
        {
            "id": "ORD-005",
            "customer": {
                "first_name": "Eva",
                "last_name": "Martinez",
                "email": "eva@example.com",
            },
            "fulfillment": {
                "instructions": "Signature required - high value package",
                "fulfillment_date": "2025-10-22",
                "shipping_address": {
                    "formatted_address": "654 Sunset Drive, Staten Island, NY 10314",
                    "latitude": "40.5795",
                    "longitude": "-74.1502",
                },
            },
            "status": "pending",
            "total": 678.25,
            "order_entries": [
                {
                    "product_name": "Smart Watch",
                    "unit_quantity": 1,
                    "package_name": "Small Box",
                },
                {
                    "product_name": "Charging Cable",
                    "unit_quantity": 2,
                    "package_name": "Package",
                },
            ],
        },
    ]

    return [Order(data) for data in sample_data]


def main():
    """Main application entry point"""
    try:
        # Parse command line arguments
        args = parse_arguments()

        # Setup logging
        setup_logging(args.log_level)
        logger = logging.getLogger(__name__)

        logger.info("Starting Delivery Route Optimizer")

        # Handle demo mode or API mode
        if args.demo:
            logger.info("Running in demo mode with sample data")
            orders = create_sample_orders()
            logger.info(f"Created {len(orders)} sample orders")
            config = {
                "output_file": "demo_delivery_routes.csv"
            }  # Default config for demo
        else:
            # Validate date arguments for API mode
            if not (args.date or (args.start_date and args.end_date)):
                logger.error("Date arguments are required when not in demo mode")
                logger.error(
                    "Use --date YYYY-MM-DD or --start-date YYYY-MM-DD --end-date YYYY-MM-DD"
                )
                return 1

            # Load configuration
            try:
                config = load_configuration()
                logger.info("Configuration loaded successfully")
            except ValueError as e:
                logger.error(f"Configuration error: {e}")
                logger.error("Please check your .env file or environment variables")
                return 1

            # Initialize components
            logger.info("Initializing API authenticator...")
            authenticator = APIAuthenticator(
                config["api_base_url"], config["api_username"], config["api_password"]
            )

            # Authenticate
            logger.info("Authenticating with API...")
            if not authenticator.authenticate():
                logger.error("Authentication failed")
                return 1

            # Initialize API client
            orders_client = OrdersAPIClient(authenticator)

            # Parse dates and fetch orders
            logger.info("Fetching orders...")
            if args.date:
                fulfillment_date = parse_date(args.date)
                orders = orders_client.fetch_orders_by_fulfillment_date(
                    fulfillment_date
                )
                date_info = f"date {fulfillment_date}"
            else:
                start_date = parse_date(args.start_date)
                end_date = parse_date(args.end_date)
                orders = orders_client.fetch_orders_by_date_range(start_date, end_date)
                date_info = f"date range {start_date} to {end_date}"

            if not orders:
                logger.warning(f"No orders found for {date_info}")
                return 0

            logger.info(f"Found {len(orders)} orders with valid coordinates")

        # Initialize route optimizer
        depot_location = None
        if args.depot_lat is not None and args.depot_lng is not None:
            depot_location = (args.depot_lat, args.depot_lng)
            logger.info(f"Using depot location: {depot_location}")

        route_optimizer = RouteOptimizer(starting_location=depot_location)

        # Optimize route
        logger.info(f"Optimizing delivery route using {args.algorithm} algorithm...")
        optimized_orders, total_distance, optimization_info = (
            route_optimizer.optimize_route(orders, algorithm=args.algorithm)
        )

        if not optimized_orders:
            logger.error("Route optimization failed")
            return 1

        logger.info(f"Route optimization completed successfully")
        logger.info(f"Total distance: {total_distance:.2f} km")

        # Generate output files based on format selection
        generated_files = []

        if args.format in ["csv", "both"]:
            logger.info("Generating CSV output...")
            csv_generator = CSVGenerator(output_dir=args.output_dir)

            output_filename = args.output or config["output_file"]
            csv_filepath = csv_generator.generate_delivery_csv(
                optimized_orders,
                filename=output_filename,
                optimization_info=optimization_info,
            )

            # Generate CSV summary report
            summary_filepath = csv_generator.generate_summary_report(
                optimized_orders, optimization_info
            )

            # Validate CSV output
            if csv_generator.validate_csv_output(csv_filepath):
                logger.info(f"✅ CSV generated: {csv_filepath}")
                logger.info(f"✅ CSV summary generated: {summary_filepath}")
                generated_files.extend([csv_filepath, summary_filepath])
            else:
                logger.error("CSV validation failed")
                return 1

        if args.format in ["pdf", "pdf-detailed", "both"]:
            logger.info("Generating PDF output...")
            pdf_generator = PDFGenerator(output_dir=args.output_dir)

            # Generate compact PDF
            if args.format in ["pdf", "both"]:
                pdf_filename = args.pdf_filename or None
                # Format title - use the original string or format the parsed date
                if args.date:
                    pdf_title = f"CFC Delivery Route: {args.date}"
                elif args.start_date and args.end_date:
                    pdf_title = (
                        f"CFC Delivery Route: {args.start_date} to {args.end_date}"
                    )
                else:
                    pdf_title = "CFC Delivery Route"
                pdf_filepath = pdf_generator.generate_delivery_pdf(
                    optimized_orders,
                    filename=pdf_filename,
                    optimization_info=optimization_info,
                    title=pdf_title,
                )
                logger.info(f"✅ Compact PDF generated: {pdf_filepath}")
                generated_files.append(pdf_filepath)

            # Generate detailed PDF
            if args.format == "pdf-detailed":
                detailed_pdf_filepath = pdf_generator.generate_detailed_pdf(
                    optimized_orders, optimization_info, filename=args.pdf_filename
                )
                logger.info(f"✅ Detailed PDF generated: {detailed_pdf_filepath}")
                generated_files.append(detailed_pdf_filepath)

        if generated_files:

            # Print summary to console
            print(f"\n{'='*50}")
            print("DELIVERY ROUTE OPTIMIZATION COMPLETE")
            print(f"{'='*50}")
            print(f"Orders processed: {len(optimized_orders)}")
            print(f"Total distance: {total_distance:.2f} km")
            print(f"Algorithm used: {optimization_info.get('algorithm_used', 'N/A')}")
            print(f"Output format: {args.format}")

            print(f"\nGenerated files:")
            for file_path in generated_files:
                print(f"  📄 {file_path}")

            if depot_location:
                print(
                    f"\nDepot location: {depot_location[0]:.6f}, {depot_location[1]:.6f}"
                )

            print(f"\nDelivery sequence:")
            for i, order in enumerate(optimized_orders, 1):
                print(f"  {i}. {order.display_name} - Order #{order.order_id}")

            if args.format in ["pdf", "pdf-detailed", "both"]:
                print(
                    f"\n📄 PDF files provide compact route summaries for operational use!"
                )
            else:
                print(f"\n📍 Open the CSV file for complete delivery details!")

        else:
            logger.error("No output files were generated successfully")
            return 1

        return 0

    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
