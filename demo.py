#!/usr/bin/env python3
"""
Demo script for the Delivery Route Optimizer

This script demonstrates the application functionality using sample data
without requiring a real API connection.
"""

import sys
import logging
from datetime import date
from typing import List
from orders_client import Order
from route_optimizer import RouteOptimizer
from csv_generator import CSVGenerator
from pdf_generator import PDFGenerator

# Sample order data
SAMPLE_ORDERS_DATA = [
    {
        "order_number": "ORD-001",
        "customer_name": "Alice Johnson",
        "customer_notes": "Leave package at front door",
        "fulfillment_date": "2025-10-22",
        "address": {
            "street": "123 Main St",
            "city": "New York",
            "state": "NY",
            "zip": "10001",
        },
        "location": {"lat": 40.7589, "lng": -73.9851},
    },
    {
        "order_number": "ORD-002",
        "customer_name": "Bob Smith",
        "customer_notes": "Ring doorbell twice, apartment 4B",
        "fulfillment_date": "2025-10-22",
        "address": {
            "street": "456 Oak Avenue",
            "city": "Brooklyn",
            "state": "NY",
            "zip": "11201",
        },
        "location": {"lat": 40.6892, "lng": -73.9442},
    },
    {
        "order_number": "ORD-003",
        "customer_name": "Carol Davis",
        "customer_notes": "Call customer on arrival - fragile items",
        "fulfillment_date": "2025-10-22",
        "address": {
            "street": "789 Pine Street",
            "city": "Queens",
            "state": "NY",
            "zip": "11354",
        },
        "location": {"lat": 40.7614, "lng": -73.8370},
    },
    {
        "order_number": "ORD-004",
        "customer_name": "David Wilson",
        "customer_notes": "Business delivery - ask for receiving department",
        "fulfillment_date": "2025-10-22",
        "address": {
            "street": "321 Business Blvd",
            "city": "Manhattan",
            "state": "NY",
            "zip": "10018",
        },
        "location": {"lat": 40.7505, "lng": -73.9934},
    },
    {
        "order_number": "ORD-005",
        "customer_name": "Eva Martinez",
        "customer_notes": "Signature required - high value package",
        "fulfillment_date": "2025-10-22",
        "address": {
            "street": "654 Sunset Drive",
            "city": "Staten Island",
            "state": "NY",
            "zip": "10314",
        },
        "location": {"lat": 40.5795, "lng": -74.1502},
    },
]


def setup_demo_logging():
    """Setup logging for demo"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def create_sample_orders() -> List[Order]:
    """Create sample orders from demo data"""
    orders = []
    for order_data in SAMPLE_ORDERS_DATA:
        orders.append(Order(order_data))
    return orders


def demo_basic_optimization():
    """Demo basic route optimization without depot"""
    print("=" * 60)
    print("DEMO 1: Basic Route Optimization (No Depot)")
    print("=" * 60)

    # Create sample orders
    orders = create_sample_orders()
    print(f"Created {len(orders)} sample orders")

    # Initialize route optimizer without depot
    optimizer = RouteOptimizer()

    # Optimize route using automatic algorithm selection
    optimized_orders, total_distance, optimization_info = optimizer.optimize_route(
        orders, "auto"
    )

    print(f"\nOptimization Results:")
    print(f"Algorithm used: {optimization_info['algorithm_used']}")
    print(f"Total distance: {total_distance:.2f} km")
    print(f"Number of stops: {len(optimized_orders)}")

    print(f"\nOptimal delivery sequence:")
    for i, order in enumerate(optimized_orders, 1):
        print(f"  {i}. {order.customer_name} - {order.order_number}")
        print(f"     Address: {order.address}")
        print(f"     Notes: {order.customer_notes}")
        print()


def demo_depot_optimization():
    """Demo route optimization with depot location"""
    print("=" * 60)
    print("DEMO 2: Route Optimization with Depot")
    print("=" * 60)

    # Create sample orders
    orders = create_sample_orders()

    # Set depot location (Manhattan distribution center)
    depot_location = (40.7505, -73.9934)  # Manhattan
    print(f"Depot location: {depot_location}")

    # Initialize route optimizer with depot
    optimizer = RouteOptimizer(starting_location=depot_location)

    # Optimize route
    optimized_orders, total_distance, optimization_info = optimizer.optimize_route(
        orders, "2opt"
    )

    print(f"\nOptimization Results:")
    print(f"Algorithm used: {optimization_info['algorithm_used']}")
    print(f"Total distance: {total_distance:.2f} km")
    print(f"Number of stops: {len(optimized_orders)}")

    print(f"\nOptimal delivery sequence (starting and ending at depot):")
    print("  START: Distribution Center (Depot)")
    for i, order in enumerate(optimized_orders, 1):
        print(f"  {i}. {order.customer_name} - {order.order_number}")
        print(f"     Address: {order.address}")
    print("  END: Return to Distribution Center (Depot)")


def demo_csv_generation():
    """Demo CSV file generation"""
    print("=" * 60)
    print("DEMO 3: CSV Generation")
    print("=" * 60)

    # Create sample orders and optimize
    orders = create_sample_orders()
    depot_location = (40.7505, -73.9934)

    optimizer = RouteOptimizer(starting_location=depot_location)
    optimized_orders, total_distance, optimization_info = optimizer.optimize_route(
        orders, "auto"
    )

    # Generate CSV
    csv_generator = CSVGenerator(output_dir="./demo_output/")

    csv_filepath = csv_generator.generate_delivery_csv(
        optimized_orders,
        filename="demo_delivery_route.csv",
        optimization_info=optimization_info,
    )

    print(f"CSV file generated: {csv_filepath}")

    # Generate summary report
    report_filepath = csv_generator.generate_summary_report(
        optimized_orders, optimization_info, filename="demo_summary_report.csv"
    )

    print(f"Summary report generated: {report_filepath}")

    # Validate CSV
    if csv_generator.validate_csv_output(csv_filepath):
        print("✅ CSV validation successful!")
    else:
        print("❌ CSV validation failed!")


def demo_pdf_generation():
    """Demo PDF file generation"""
    print("=" * 60)
    print("DEMO 4: PDF Generation")
    print("=" * 60)

    # Create sample orders and optimize
    orders = create_sample_orders()
    depot_location = (40.7505, -73.9934)

    optimizer = RouteOptimizer(starting_location=depot_location)
    optimized_orders, total_distance, optimization_info = optimizer.optimize_route(
        orders, "auto"
    )

    # Generate PDF
    pdf_generator = PDFGenerator(output_dir="./demo_output/")

    # Generate compact PDF
    pdf_filepath = pdf_generator.generate_delivery_pdf(
        optimized_orders,
        filename="demo_delivery_route.pdf",
        optimization_info=optimization_info,
        title="CFC Delivery Route: 2025-10-16",  # Demo title
    )

    print(f"📄 Compact PDF generated: {pdf_filepath}")

    # Generate detailed PDF report
    detailed_pdf_filepath = pdf_generator.generate_detailed_pdf(
        optimized_orders, optimization_info, filename="demo_detailed_report.pdf"
    )

    print(f"📋 Detailed PDF report generated: {detailed_pdf_filepath}")
    print("\n📊 PDF Features:")
    print("   • Route information summary at top")
    print("   • Compact order table with key details")
    print("   • Order summaries with item details")
    print("   • Professional formatting for operational use")


def demo_algorithm_comparison():
    """Demo different optimization algorithms"""
    print("=" * 60)
    print("DEMO 5: Algorithm Comparison")
    print("=" * 60)

    orders = create_sample_orders()
    algorithms = ["nearest_neighbor", "2opt", "brute_force"]

    print(f"Comparing algorithms for {len(orders)} orders:\n")

    results = []
    for algorithm in algorithms:
        try:
            optimizer = RouteOptimizer()
            optimized_orders, total_distance, optimization_info = (
                optimizer.optimize_route(orders, algorithm)
            )

            results.append(
                {
                    "algorithm": algorithm,
                    "distance": total_distance,
                    "orders": len(optimized_orders),
                }
            )

            print(f"{algorithm.upper():<20}: {total_distance:.2f} km")

        except Exception as e:
            print(f"{algorithm.upper():<20}: Error - {str(e)}")

    if results:
        best_result = min(results, key=lambda x: x["distance"])
        print(
            f"\nBest algorithm: {best_result['algorithm'].upper()} ({best_result['distance']:.2f} km)"
        )


def main():
    """Run all demos"""
    setup_demo_logging()

    print("🚚 DELIVERY ROUTE OPTIMIZER - DEMO")
    print("This demo showcases the application functionality using sample data")
    print()

    try:
        # Run demos
        demo_basic_optimization()
        print("\n" + "=" * 60 + "\n")

        demo_depot_optimization()
        print("\n" + "=" * 60 + "\n")

        demo_csv_generation()
        print("\n" + "=" * 60 + "\n")

        demo_pdf_generation()
        print("\n" + "=" * 60 + "\n")

        demo_algorithm_comparison()

        print("\n" + "=" * 60)
        print("✅ All demos completed successfully!")
        print("📁 Check the 'demo_output' folder for generated CSV and PDF files")
        print("=" * 60)

    except Exception as e:
        print(f"❌ Demo error: {str(e)}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
