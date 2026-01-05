# src/process.py
from enum import Enum

class State(Enum):
    NEW = 1
    READY = 2
    RUNNING = 3
    WAITING = 4
    TERMINATED = 5

class Process:
    def __init__(self, pid, arrival_time, cpu_burst, io_burst, priority):
        self.pid = pid
        self.arrival_time = arrival_time
        self.cpu_burst = cpu_burst
        self.remaining_cpu = cpu_burst
        self.io_burst = io_burst
        self.original_priority = priority
        self.current_priority = priority
        self.state = State.NEW
        # Statistics
        self.waiting_time = 0
        self.turnaround_time = 0
        self.response_time = -1
        self.completion_time = 0
        self.start_time = -1  # first run time