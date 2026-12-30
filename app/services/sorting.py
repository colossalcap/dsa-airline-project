"""
Sorting service.
Provides the Quick Sort used to order the airport list alphabetically.
"""
import logging
import random
import time

logger = logging.getLogger(__name__)


def _partition(items, low, high, key_func):
    """Lomuto partition around a random pivot. Returns the pivot's final index."""
    rand_idx = random.randint(low, high)
    items[rand_idx], items[high] = items[high], items[rand_idx]

    pivot = key_func(items[high])
    boundary = low  # Everything before this index is <= the pivot
    for j in range(low, high):
        if key_func(items[j]) <= pivot:
            items[boundary], items[j] = items[j], items[boundary]
            boundary += 1

    items[boundary], items[high] = items[high], items[boundary]
    return boundary


def _quick_sort_range(items, low, high, key_func):
    """
    Sorts items[low..high] in place. Only the smaller side is sorted by a recursive call
    and the larger side by the loop, so the call depth never exceeds O(log n).
    """
    while low < high:
        pivot_idx = _partition(items, low, high, key_func)
        if pivot_idx - low < high - pivot_idx:
            _quick_sort_range(items, low, pivot_idx - 1, key_func)
            low = pivot_idx + 1
        else:
            _quick_sort_range(items, pivot_idx + 1, high, key_func)
            high = pivot_idx - 1


def quick_sort(arr, key_func):
    """Sorts arr in place by key_func using Quick Sort with a random pivot, and returns it."""
    t_start = time.perf_counter()
    _quick_sort_range(arr, 0, len(arr) - 1, key_func)
    logger.info("Quick Sort: %d items in %.2f ms", len(arr), (time.perf_counter() - t_start) * 1000)
    return arr
