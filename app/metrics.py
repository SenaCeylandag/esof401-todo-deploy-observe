from prometheus_client import Counter, Gauge, Histogram

# total number of HTTP requests, split by method, endpoint and status code
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status"],
)

# how long each request took (seconds)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)

# how many todos are stored right now
TODO_COUNT = Gauge("todos_current", "Number of todos currently stored")
