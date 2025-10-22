"""
API client for fetching and processing orders
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, date
import logging
from auth import APIAuthenticator

logger = logging.getLogger(__name__)


class Order:
    """Data class representing an order"""

    def __init__(self, data: Dict[str, Any]):
        self.raw_data = data
        self.order_id = data.get("id", "")

        # Customer information
        customer = data.get("customer", {})
        first_name = customer.get("first_name", "")
        last_name = customer.get("last_name", "")
        self.customer_name = f"{first_name} {last_name}".strip()
        self.customer_email = customer.get("email", "")
        self.company = customer.get("company", "")
        self.phone = customer.get("phone", "")
        self.customer_notes = data.get("customer_note", "")

        # Notes and instructions
        fulfillment = data.get("fulfillment", {})
        self.fulfillment_date = fulfillment.get("fulfillment_date", "")

        # Address and location from shipping_address
        shipping_address = fulfillment.get("shipping_address", {})
        self.address = shipping_address.get("formatted_address", "")
        self.latitude = float(shipping_address.get("latitude", 0))
        self.longitude = float(shipping_address.get("longitude", 0))

        # Order details
        self.status = data.get("status", "")
        self.total = data.get("total", 0)
        self.order_entries = data.get("order_entries", [])

    def get_order_items(self) -> List[str]:
        """Get a list of order items as individual strings"""
        items = []
        for entry in self.order_entries:
            product_name = entry.get("product_name", "")
            quantity = entry.get("unit_quantity", 1)
            package_name = entry.get("package_name", "")

            # Check for product description that might contain HTML
            description = entry.get("product_description", "") or entry.get(
                "description", ""
            )

            item_text = f"{quantity} {package_name} {product_name}"
            if description:
                item_text += f" - {description}"

            items.append(item_text)
        return items

    def get_order_items_by_vendor(self) -> Dict[str, List[str]]:
        """Get order items grouped by vendor name"""
        vendors = {}
        for entry in self.order_entries:
            vendor_name = entry.get("vendor_name", "Unknown Vendor")
            product_name = entry.get("product_name", "")
            quantity = entry.get("unit_quantity", 1)
            package_name = entry.get("package_name", "")

            # Check for product description that might contain HTML
            description = entry.get("product_description", "") or entry.get(
                "description", ""
            )

            item_text = f"{quantity} {package_name} {product_name}"
            if description:
                item_text += f" - {description}"

            if vendor_name not in vendors:
                vendors[vendor_name] = []
            vendors[vendor_name].append(item_text)

        return vendors

    def get_order_summary(self) -> str:
        """Get a summary of order items as a formatted string"""
        return "; ".join(self.get_order_items())

    @property
    def display_name(self) -> str:
        """Get display name with company if available"""
        if self.company and self.company.strip():
            return f"{self.company} ({self.customer_name})"
        else:
            return self.customer_name

    def has_valid_coordinates(self) -> bool:
        """Check if order has valid lat/lng coordinates"""
        return self.latitude != 0 and self.longitude != 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert order to dictionary for CSV output"""
        return {
            "order_id": self.order_id,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "company": self.company,
            "phone": self.phone,
            "display_name": self.display_name,
            "address": self.address,
            "customer_notes": self.customer_notes,
            "fulfillment_date": self.fulfillment_date,
            "status": self.status,
            "total": self.total,
            "order_summary": self.get_order_summary(),
            "latitude": self.latitude,
            "longitude": self.longitude,
        }


class OrdersAPIClient:
    """Client for interacting with orders API"""

    def __init__(self, authenticator: APIAuthenticator):
        self.auth = authenticator

    def fetch_orders_by_fulfillment_date(self, fulfillment_date: date) -> List[Order]:
        """
        Fetch orders filtered by fulfillment date

        Args:
            fulfillment_date: Date to filter orders by

        Returns:
            List of Order objects
        """
        try:
            # Format date for API (adjust format as needed for your API)
            date_str = fulfillment_date.strftime("%Y-%m-%d")

            # Make API request (adjust endpoint and parameters as needed)
            params = {
                "fulfillment_date_start": date_str,
                "fulfillment_date_end": date_str,
            }

            logger.info(f"Fetching orders for fulfillment date: {date_str}")
            response = self.auth.make_request("GET", "/orders", params=params)

            orders_data = response.json()

            # Handle paginated response format
            if isinstance(orders_data, dict) and "results" in orders_data:
                orders_list = orders_data["results"]
                # Log pagination info if available
                count = orders_data.get("count", len(orders_list))
                logger.info(
                    f"Found {count} total orders, processing {len(orders_list)} in this page"
                )
            elif isinstance(orders_data, dict):
                # Fallback for other formats
                if "orders" in orders_data:
                    orders_list = orders_data["orders"]
                elif "data" in orders_data:
                    orders_list = orders_data["data"]
                else:
                    orders_list = [orders_data]
            else:
                orders_list = orders_data

            # Convert to Order objects
            orders = []
            for order_data in orders_list:
                try:
                    order = Order(order_data)
                    if order.has_valid_coordinates():
                        orders.append(order)
                    else:
                        logger.warning(
                            f"Order {order.order_id} has invalid coordinates, skipping"
                        )
                except Exception as e:
                    logger.error(f"Error processing order data: {str(e)}")
                    continue

            logger.info(
                f"Successfully fetched {len(orders)} orders with valid coordinates"
            )
            return orders

        except Exception as e:
            logger.error(f"Error fetching orders: {str(e)}")
            raise

    def fetch_orders_by_date_range(
        self, start_date: date, end_date: date
    ) -> List[Order]:
        """
        Fetch orders within a date range

        Args:
            start_date: Start date for filtering
            end_date: End date for filtering

        Returns:
            List of Order objects
        """
        try:
            start_str = start_date.strftime("%Y-%m-%d")
            end_str = end_date.strftime("%Y-%m-%d")

            params = {
                "fulfillment_date_start": start_str,
                "fulfillment_date_end": end_str,
            }

            logger.info(f"Fetching orders from {start_str} to {end_str}")
            response = self.auth.make_request("GET", "/orders", params=params)

            orders_data = response.json()

            # Handle paginated response format
            if isinstance(orders_data, dict) and "results" in orders_data:
                orders_list = orders_data["results"]
                # Log pagination info if available
                count = orders_data.get("count", len(orders_list))
                logger.info(
                    f"Found {count} total orders, processing {len(orders_list)} in this page"
                )
            elif isinstance(orders_data, dict):
                # Fallback for other formats
                if "orders" in orders_data:
                    orders_list = orders_data["orders"]
                elif "data" in orders_data:
                    orders_list = orders_data["data"]
                else:
                    orders_list = [orders_data]
            else:
                orders_list = orders_data

            orders = []
            for order_data in orders_list:
                try:
                    order = Order(order_data)
                    if order.has_valid_coordinates():
                        orders.append(order)
                    else:
                        logger.warning(
                            f"Order {order.order_id} has invalid coordinates, skipping"
                        )
                except Exception as e:
                    logger.error(f"Error processing order data: {str(e)}")
                    continue

            logger.info(
                f"Successfully fetched {len(orders)} orders with valid coordinates"
            )
            return orders

        except Exception as e:
            logger.error(f"Error fetching orders: {str(e)}")
            raise
