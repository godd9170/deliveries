# Delivery Route Optimizer

A Python application that authenticates with an API, fetches orders by fulfillment date, optimizes delivery routes using Traveling Salesman Problem algorithms, and outputs a CSV with the optimal delivery sequence.

## Features

- **API Authentication**: Secure username/password authentication with basic auth
- **Order Filtering**: Fetch orders by specific fulfillment date or date range
- **Route Optimization**: Multiple TSP algorithms (brute force, nearest neighbor, 2-opt)
- **Depot Support**: Optional starting/ending location for delivery routes
- **CSV Output**: Professional CSV format with delivery sequence and customer details
- **Flexible Configuration**: Environment-based configuration with command-line overrides

## Installation

### Quick Setup with uv (Recommended)

1. Clone or download the project files
2. Run the setup script:

```bash
./setup.sh
```

This will automatically:
- Install uv if not present
- Create a virtual environment
- Install all dependencies
- Create configuration files

### Manual Setup

1. Install uv if you don't have it:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. Initialize the project:

```bash
uv init --no-readme --python 3.11
uv sync
```

3. Create environment configuration:

```bash
cp .env.example .env
```

4. Edit `.env` file with your API credentials:

```env
API_BASE_URL=https://your-api-endpoint.com
API_USERNAME=your_username
API_PASSWORD=your_password
OUTPUT_FILE=delivery_routes.csv
```

## Usage

### Basic Usage

Optimize delivery routes for a specific date:

```bash
uv run delivery_optimizer.py --date 2025-10-22
```

### Advanced Usage

With depot location (starting/ending point):

```bash
uv run delivery_optimizer.py --date 2025-10-22 --depot-lat 40.7589 --depot-lng -73.9851
```

Date range filtering:

```bash
uv run delivery_optimizer.py --start-date 2025-10-22 --end-date 2025-10-24
```

Custom algorithm selection:

```bash
uv run delivery_optimizer.py --date 2025-10-22 --algorithm nearest_neighbor
```

Custom output file and directory:

```bash
uv run delivery_optimizer.py --date 2025-10-22 --output custom_routes.csv --output-dir ./reports/
```

13 Jasper Example

```bash
uv run python delivery_optimizer.py --date 2025-10-23 --depot-lat 44.0089146 --depot-lng -77.1508638 --format pdf --output-dir out
```

## Command Line Options

| Option | Description | Required |
|--------|-------------|----------|
| `--date` | Single fulfillment date (YYYY-MM-DD) | Yes* |
| `--start-date` | Start date for range (YYYY-MM-DD) | Yes* |
| `--end-date` | End date for range (YYYY-MM-DD) | With --start-date |
| `--depot-lat` | Depot latitude coordinate | Optional |
| `--depot-lng` | Depot longitude coordinate | Optional |
| `--algorithm` | Route optimization algorithm | Optional |
| `--output` | Output CSV filename | Optional |
| `--output-dir` | Output directory | Optional |
| `--log-level` | Logging verbosity | Optional |

*Either `--date` or `--start-date`/`--end-date` is required.

## Algorithms

- **auto** (default): Automatically selects the best algorithm based on order count
- **brute_force**: Optimal solution for ≤8 orders (exponential time complexity)
- **nearest_neighbor**: Fast heuristic algorithm (good for large datasets)
- **2opt**: Local search improvement (balances speed and quality)

## API Integration

The application expects your API to:

1. Support basic authentication with username/password
2. Have an orders endpoint that accepts fulfillment date filtering
3. Return orders with the following structure:

```json
{
  "orders": [
    {
      "order_number": "ORD-12345",
      "customer_name": "John Doe",
      "customer_notes": "Ring doorbell twice",
      "fulfillment_date": "2025-10-22",
      "address": {
        "street": "123 Main St",
        "city": "New York",
        "state": "NY",
        "zip": "10001"
      },
      "location": {
        "lat": 40.7589,
        "lng": -73.9851
      }
    }
  ]
}
```

### Customizing API Integration

If your API has a different structure, modify the following files:

- `auth.py`: Update authentication endpoint and method
- `orders_client.py`: Adjust API endpoints and response parsing
- `orders_client.Order`: Update data mapping for your order structure

## Output Format

The generated CSV includes:

- **delivery_order**: Sequence number for optimal route
- **customer_name**: Customer name
- **order_number**: Order identifier
- **address**: Full delivery address
- **customer_notes**: Special delivery instructions
- **latitude/longitude**: Coordinates for each location

### Sample Output

```csv
delivery_order,customer_name,order_number,address,customer_notes,latitude,longitude
1,Alice Johnson,ORD-001,123 Main St, New York, NY 10001,Leave at door,40.7589,-73.9851
2,Bob Smith,ORD-002,456 Oak Ave, Brooklyn, NY 11201,Ring doorbell,40.6892,-73.9442
3,Carol Davis,ORD-003,789 Pine St, Queens, NY 11354,Call on arrival,40.7614,-73.8370
```

## Error Handling

The application includes comprehensive error handling for:

- Network connectivity issues
- Authentication failures
- Invalid API responses
- Missing or invalid coordinates
- File I/O errors

Check the log file `delivery_optimizer.log` for detailed error information.

## Dependencies

- **requests**: HTTP client for API communication
- **pandas**: Data manipulation and CSV generation
- **numpy**: Numerical computations for route optimization
- **scipy**: Scientific computing (distance calculations)
- **python-dotenv**: Environment variable management

## Project Structure

```
deliveries/
├── delivery_optimizer.py    # Main application
├── auth.py                 # Authentication handler
├── orders_client.py        # API client and order models
├── route_optimizer.py      # TSP algorithms and route optimization
├── csv_generator.py        # CSV output generation
├── requirements.txt        # Python dependencies
├── .env.example           # Environment configuration template
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

## Contributing

To extend the application:

1. **Add new algorithms**: Implement in `RouteOptimizer` class
2. **Custom output formats**: Extend `CSVGenerator` class
3. **Additional API endpoints**: Modify `OrdersAPIClient` class
4. **New authentication methods**: Extend `APIAuthenticator` class

## Troubleshooting

### Common Issues

1. **Import errors**: Install dependencies with `uv sync` or run `./setup.sh`
2. **Authentication failed**: Check API credentials in `.env` file
3. **No orders found**: Verify date format (YYYY-MM-DD) and API endpoint
4. **Invalid coordinates**: Ensure orders have valid lat/lng values
5. **Permission errors**: Check write permissions for output directory

### Debug Mode

Run with debug logging for detailed information:

```bash
uv run delivery_optimizer.py --date 2025-10-22 --log-level DEBUG
```

## License

This project is provided as-is for educational and commercial use.