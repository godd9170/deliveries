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
    python delivery_optimizer.py --date 2025-10-22 --depot-lat 40.7589 --depot-lng -73.9851
    python delivery_optimizer.py --start-date 2025-10-22 --end-date 2025-10-24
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
from orders_client import OrdersAPIClient
from route_optimizer import RouteOptimizer
from csv_generator import CSVGenerator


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
  %(prog)s --date 2025-10-22 --depot-lat 40.7589 --depot-lng -73.9851
  %(prog)s --start-date 2025-10-22 --end-date 2025-10-24
  %(prog)s --date 2025-10-22 --algorithm nearest_neighbor
        """,
    )

    # Date options (mutually exclusive)
    date_group = parser.add_mutually_exclusive_group(required=True)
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
        default="./",
        help="Output directory for CSV files (default: current directory)",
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


def main():
    """Main application entry point"""
    try:
        # Parse command line arguments
        args = parse_arguments()

        # Setup logging
        setup_logging(args.log_level)
        logger = logging.getLogger(__name__)

        logger.info("Starting Delivery Route Optimizer")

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
            orders = orders_client.fetch_orders_by_fulfillment_date(fulfillment_date)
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

        # Generate CSV output
        logger.info("Generating CSV output...")
        csv_generator = CSVGenerator(output_dir=args.output_dir)

        output_filename = args.output or config["output_file"]
        csv_filepath = csv_generator.generate_delivery_csv(
            optimized_orders,
            filename=output_filename,
            optimization_info=optimization_info,
        )

        # Validate output
        if csv_generator.validate_csv_output(csv_filepath):
            logger.info(f"✅ Success! Delivery route CSV generated: {csv_filepath}")

            # Print summary to console
            print(f"\n{'='*50}")
            print("DELIVERY ROUTE OPTIMIZATION COMPLETE")
            print(f"{'='*50}")
            print(f"Orders processed: {len(optimized_orders)}")
            print(f"Total distance: {total_distance:.2f} km")
            print(f"Algorithm used: {optimization_info.get('algorithm_used', 'N/A')}")
            print(f"Output file: {csv_filepath}")

            if depot_location:
                print(
                    f"Depot location: {depot_location[0]:.6f}, {depot_location[1]:.6f}"
                )

            print(f"\nDelivery sequence:")
            for i, order in enumerate(optimized_orders, 1):
                print(f"  {i}. {order.display_name} - Order #{order.order_id}")

            print(f"\n📍 Open the CSV file for complete delivery details!")

        else:
            logger.error("CSV validation failed")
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
