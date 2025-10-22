"""
Route optimization module using Traveling Salesman Problem algorithms
"""

import numpy as np
from typing import List, Tuple, Dict, Any
from scipy.spatial.distance import pdist, squareform
from itertools import permutations
import logging
from orders_client import Order

logger = logging.getLogger(__name__)


class RouteOptimizer:
    """Optimize delivery routes using various TSP algorithms"""

    def __init__(self, starting_location: Tuple[float, float] = None):
        """
        Initialize route optimizer

        Args:
            starting_location: (lat, lng) tuple for the starting/ending depot location
        """
        self.starting_location = starting_location

    def calculate_distance(
        self, lat1: float, lng1: float, lat2: float, lng2: float
    ) -> float:
        """
        Calculate distance between two points using Haversine formula

        Returns distance in kilometers
        """
        # Convert latitude and longitude from degrees to radians
        lat1, lng1, lat2, lng2 = map(np.radians, [lat1, lng1, lat2, lng2])

        # Haversine formula
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlng / 2) ** 2
        c = 2 * np.arcsin(np.sqrt(a))

        # Radius of Earth in kilometers
        r = 6371

        return c * r

    def create_distance_matrix(self, orders: List[Order]) -> np.ndarray:
        """
        Create distance matrix between all delivery locations

        Args:
            orders: List of Order objects with lat/lng coordinates

        Returns:
            Distance matrix as numpy array
        """
        n = len(orders)

        # Include starting location if provided
        if self.starting_location:
            n += 1

        distance_matrix = np.zeros((n, n))

        # Get coordinates
        coords = []
        if self.starting_location:
            coords.append(self.starting_location)

        for order in orders:
            coords.append((order.latitude, order.longitude))

        # Calculate distances
        for i in range(n):
            for j in range(n):
                if i != j:
                    lat1, lng1 = coords[i]
                    lat2, lng2 = coords[j]
                    distance_matrix[i][j] = self.calculate_distance(
                        lat1, lng1, lat2, lng2
                    )

        return distance_matrix

    def solve_tsp_brute_force(
        self, distance_matrix: np.ndarray
    ) -> Tuple[List[int], float]:
        """
        Solve TSP using brute force (only suitable for small number of locations)

        Args:
            distance_matrix: Distance matrix between locations

        Returns:
            Tuple of (optimal_route_indices, total_distance)
        """
        n = len(distance_matrix)

        if n > 10:
            logger.warning("Brute force TSP not recommended for more than 10 locations")
            return self.solve_tsp_nearest_neighbor(distance_matrix)

        # Generate all possible routes (excluding starting point if present)
        if self.starting_location:
            # Start and end at depot (index 0)
            locations = list(range(1, n))
            best_distance = float("inf")
            best_route = None

            for perm in permutations(locations):
                route = [0] + list(perm) + [0]
                distance = self.calculate_route_distance(route, distance_matrix)

                if distance < best_distance:
                    best_distance = distance
                    best_route = route

        else:
            # No fixed starting point
            locations = list(range(n))
            best_distance = float("inf")
            best_route = None

            for perm in permutations(locations):
                route = list(perm)
                distance = self.calculate_route_distance(route, distance_matrix)

                if distance < best_distance:
                    best_distance = distance
                    best_route = route

        return best_route, best_distance

    def solve_tsp_nearest_neighbor(
        self, distance_matrix: np.ndarray
    ) -> Tuple[List[int], float]:
        """
        Solve TSP using nearest neighbor heuristic

        Args:
            distance_matrix: Distance matrix between locations

        Returns:
            Tuple of (route_indices, total_distance)
        """
        n = len(distance_matrix)

        # Start from depot if available, otherwise start from first location
        start_idx = 0 if self.starting_location else 0

        unvisited = set(range(n))
        if self.starting_location:
            unvisited.remove(start_idx)

        route = [start_idx]
        current = start_idx

        # Visit nearest unvisited location
        while unvisited:
            nearest = min(unvisited, key=lambda x: distance_matrix[current][x])
            route.append(nearest)
            unvisited.remove(nearest)
            current = nearest

        # Return to start if we have a depot
        if self.starting_location and route[-1] != start_idx:
            route.append(start_idx)

        total_distance = self.calculate_route_distance(route, distance_matrix)

        return route, total_distance

    def solve_tsp_2opt(
        self, distance_matrix: np.ndarray, initial_route: List[int] = None
    ) -> Tuple[List[int], float]:
        """
        Improve TSP solution using 2-opt local search

        Args:
            distance_matrix: Distance matrix between locations
            initial_route: Starting route for improvement

        Returns:
            Tuple of (improved_route_indices, total_distance)
        """
        if initial_route is None:
            initial_route, _ = self.solve_tsp_nearest_neighbor(distance_matrix)

        route = initial_route[:]
        improved = True

        while improved:
            improved = False

            for i in range(1, len(route) - 1):
                for j in range(i + 1, len(route)):
                    # Skip if we're dealing with depot constraints
                    if self.starting_location and (i == 0 or j == len(route) - 1):
                        continue

                    # Try 2-opt swap
                    new_route = route[:i] + route[i : j + 1][::-1] + route[j + 1 :]

                    current_distance = self.calculate_route_distance(
                        route, distance_matrix
                    )
                    new_distance = self.calculate_route_distance(
                        new_route, distance_matrix
                    )

                    if new_distance < current_distance:
                        route = new_route
                        improved = True

        total_distance = self.calculate_route_distance(route, distance_matrix)
        return route, total_distance

    def calculate_route_distance(
        self, route: List[int], distance_matrix: np.ndarray
    ) -> float:
        """Calculate total distance for a given route"""
        total_distance = 0
        for i in range(len(route) - 1):
            total_distance += distance_matrix[route[i]][route[i + 1]]
        return total_distance

    def optimize_route(
        self, orders: List[Order], algorithm: str = "auto"
    ) -> Tuple[List[Order], float, Dict[str, Any]]:
        """
        Optimize delivery route for given orders

        Args:
            orders: List of orders to optimize route for
            algorithm: 'brute_force', 'nearest_neighbor', '2opt', or 'auto'

        Returns:
            Tuple of (optimized_orders_list, total_distance_km, optimization_info)
        """
        if not orders:
            return [], 0.0, {}

        logger.info(
            f"Optimizing route for {len(orders)} orders using {algorithm} algorithm"
        )

        # Create distance matrix
        distance_matrix = self.create_distance_matrix(orders)

        # Choose algorithm
        if algorithm == "auto":
            if len(orders) <= 8:
                algorithm = "brute_force"
            else:
                algorithm = "2opt"

        # Solve TSP
        if algorithm == "brute_force":
            route_indices, total_distance = self.solve_tsp_brute_force(distance_matrix)
        elif algorithm == "nearest_neighbor":
            route_indices, total_distance = self.solve_tsp_nearest_neighbor(
                distance_matrix
            )
        elif algorithm == "2opt":
            route_indices, total_distance = self.solve_tsp_2opt(distance_matrix)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")

        # Convert indices back to orders
        optimized_orders = []
        depot_offset = 1 if self.starting_location else 0

        for idx in route_indices:
            # Skip depot indices
            if self.starting_location and idx == 0:
                continue

            order_idx = idx - depot_offset
            if 0 <= order_idx < len(orders):
                optimized_orders.append(orders[order_idx])

        optimization_info = {
            "algorithm_used": algorithm,
            "total_distance_km": total_distance,
            "num_orders": len(orders),
            "starting_location": self.starting_location,
        }

        logger.info(
            f"Route optimization completed. Total distance: {total_distance:.2f} km"
        )

        return optimized_orders, total_distance, optimization_info
