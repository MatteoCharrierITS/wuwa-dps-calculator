from engine.simulation.timeline import Timeline

class Scheduler:
    def __init__(self, timeline: Timeline):
        self.timeline = timeline

    def schedule_at(self, event: object, timestamp_ms: int, current_time_ms: int):
        """Schedule an event to be emitted at a specific timestamp.\nNB:\ttimestamp_ms is an absolute timestamp, not a delay.\n\tcurrent_time_ms has to be taken from world.current_time_ms to ensure consistency."""
        if timestamp_ms < current_time_ms:
            raise ValueError("Cannot schedule an event in the past")
        
        self.timeline.push(timestamp_ms, event)

    def schedule_in(self, event: object, delay_ms: int, current_time_ms: int):
        """Schedule an event to be emitted after a delay from the current time."""
        if delay_ms < 0:
            raise ValueError("Delay cannot be negative")
        
        self.schedule_at(event, current_time_ms + delay_ms, current_time_ms)
        
        