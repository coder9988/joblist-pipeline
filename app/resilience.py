import time
import random
import httpx
from enum import Enum
import threading

_last_request_time = 0
_request_lock = threading.Lock()
MIN_REQUEST_INTERVAL = 2.0


def pace_request():
    global _last_request_time

    with _request_lock:
        now = time.time()
        elapsed = now - _last_request_time

        if elapsed < MIN_REQUEST_INTERVAL:
            time.sleep(MIN_REQUEST_INTERVAL - elapsed)

        _last_request_time = time.time()

class FetchError(Exception):
    pass


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:

    def __init__(self, failure_threshold=3, recovery_timeout=30):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED

    def can_execute(self):
        if self.state == CircuitState.CLOSED:
            return True

        if self.state == CircuitState.OPEN:
            if (
                self.last_failure_time
                and time.time() - self.last_failure_time >= self.recovery_timeout
            ):
                self.state = CircuitState.HALF_OPEN
                return True

            return False

        return True

    def record_success(self):
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN


circuit_breaker = CircuitBreaker()


def fetch_with_retry(url, max_retries=3):
    pace_request()
    if not circuit_breaker.can_execute():
        raise FetchError("Circuit breaker is open")

    headers = {
        "User-Agent": "JobIngestionDemo/1.0"
    }

    for attempt in range(max_retries + 1):

        try:
            response = httpx.get(
                url,
                timeout=10.0,
                headers=headers
            )

            if response.status_code == 429:
                raise FetchError("Rate limited")

            if response.status_code >= 500:
                raise FetchError(
                    f"Server error: {response.status_code}"
                )

            response.raise_for_status()

            circuit_breaker.record_success()

            return response.text

        except (httpx.HTTPError, FetchError) as error:

            if attempt == max_retries:
                circuit_breaker.record_failure()

                raise FetchError(
                    f"Fetch failed after {max_retries + 1} attempts: {error}"
                )

            delay = (2 ** attempt) + random.uniform(0, 0.5)

            print(
                f"Fetch failed. Retrying in {delay:.2f}s..."
            )

            time.sleep(delay)