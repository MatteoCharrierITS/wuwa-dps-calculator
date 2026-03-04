import heapq

class Timeline:
    def __init__(self):
        self._events = [] # List of tuples (timestamp, insertion_order , event) heap
        self._insertion_counter = 0 # To maintain insertion order for events with the same timestamp

    def push(self, timestamp: int, event: object):
        self._insertion_counter += 1
        heapq.heappush(
            self._events, 
            (timestamp, self._insertion_counter, event)
            )

    def pop_next(self):
        """Returns next event and next timestamp, or None if no events are left."""
        if not self._events:
            raise IndexError("No events in timeline")
        
        timestamp, _, event = heapq.heappop(self._events)
        return timestamp, event

    def is_empty(self) -> bool:
        return len(self._events) == 0
    
    def peek_next(self):
        if not self._events:
            raise IndexError("No events")
        timestamp, _, event = self._events[0]
        return timestamp, event
