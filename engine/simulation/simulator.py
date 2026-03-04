from engine.world.world import World
from engine.simulation.timeline import Timeline
from engine.simulation.scheduler import Scheduler



class Simulator:
    def __init__(self, world: World):
        self.world = world
        self.timeline = Timeline()  
        self.scheduler = Scheduler(self.timeline)

        self.systems = [] # List of systems to run each tick

        self.world.scheduler = self.scheduler # Set the world's scheduler to this simulator's scheduler


    def run(self, max_time_ms=None, max_events=None):
        """"""
        while not self.timeline.is_empty():
            next_timestamp, _ = self.timeline.peek_next()

            if max_time_ms is not None and next_timestamp > max_time_ms:
                break

            if max_events is not None and max_events <= 0:
                break

            timestamp, event = self.timeline.pop_next()

            self.world.set_time(timestamp)

            self.world.emit(event)

            # Run all systems

            for system in self.systems:
                system.update(self.world)

            if max_events is not None:
                max_events -= 1

            self.world.end_tick() # Clean up destroyed entities, etc.


    def run_until(self, end_time_ms: int):
        """Run the simulation until a specific time is reached."""
        self.run(max_time_ms=end_time_ms, max_events=None)

    
    def step(self):
        """Run the simulation for a single tick (process the next event)."""
        self.run(max_time_ms=None, max_events=1)

