# src/simulator.py
import heapq
from process import Process, State

class Simulator:
    def __init__(self, algorithm, processes, context_switch=2, quantum=None, age_interval=100):
        self.algorithm = algorithm.upper()
        self.processes = {p.pid: p for p in processes}
        self.clock = 0
        self.event_queue = []
        self.ready_queue = []
        self.current_process = None
        self.context_switch_time = context_switch
        self.quantum = quantum
        self.age_interval = age_interval
        self.gantt = []  # list of (start, end, pid)
        self.completed = []
        self.current_start = 0
        self.counter = 0  # Added to break ties in heapq

        # Push initial arrival events
        for p in processes:
            heapq.heappush(self.event_queue, (p.arrival_time, self.counter, "ARRIVAL", p))
            self.counter += 1

        # If priority, schedule aging
        if "PRIORITY" in self.algorithm:
            heapq.heappush(self.event_queue, (self.age_interval, self.counter, "AGING", None))
            self.counter += 1

    def is_preemptive(self):
        return self.algorithm in ["SRTF", "PRIORITY_PRE"]

    def run(self):
        while self.event_queue:
            time, cnt, event_type, obj = heapq.heappop(self.event_queue)
            # Advance clock and execute if running
            if self.current_process:
                executed = time - self.clock
                self.current_process.remaining_cpu -= executed
            self.clock = time

            if event_type == "ARRIVAL":
                self.handle_arrival(obj)
            elif event_type == "CPU_COMPLETE":
                self.handle_cpu_complete(obj)
            elif event_type == "IO_COMPLETE":
                self.handle_io_complete(obj)
            elif event_type == "PREEMPT":
                self.handle_preempt(obj)
            elif event_type == "AGING":
                self.handle_aging(obj)

        return self.completed, self.clock, self.gantt

    def handle_arrival(self, p):
        p.state = State.READY
        self.add_to_ready(p)
        if self.current_process is None:
            self.dispatch()
        elif self.is_preemptive():
            if self.should_preempt(p, self.current_process):
                self.preempt_current()

    def handle_cpu_complete(self, p):
        if p != self.current_process or p.state != State.RUNNING:
            return
        self.gantt.append((self.current_start, self.clock, p.pid))
        p.remaining_cpu = 0
        if p.io_burst > 0:
            p.state = State.WAITING
            heapq.heappush(self.event_queue, (self.clock + p.io_burst, self.counter, "IO_COMPLETE", p))
            self.counter += 1
        else:
            self.complete_process(p)
        self.current_process = None
        self.dispatch()

    def handle_io_complete(self, p):
        if p.state != State.WAITING:
            return
        self.complete_process(p)

    def handle_preempt(self, p):
        if p != self.current_process or p.state != State.RUNNING:
            return
        self.gantt.append((self.current_start, self.clock, p.pid))
        p.state = State.READY
        self.add_to_ready(p)
        self.current_process = None
        self.dispatch()

    def handle_aging(self, _):
        for p in self.ready_queue:
            p.current_priority = max(1, p.current_priority - 1)  # lower better
        if len(self.completed) < len(self.processes):
            heapq.heappush(self.event_queue, (self.clock + self.age_interval, self.counter, "AGING", None))
            self.counter += 1
        if self.current_process and "PRE" in self.algorithm:
            all_candidates = self.ready_queue + [self.current_process]
            best = min(all_candidates, key=lambda pr: (pr.current_priority, pr.arrival_time))
            if best != self.current_process:
                self.preempt_current()
    def preempt_current(self):
        self.gantt.append((self.current_start, self.clock, self.current_process.pid))
        self.current_process.state = State.READY
        self.add_to_ready(self.current_process)
        self.current_process = None
        self.dispatch()

    def dispatch(self):
        if not self.ready_queue:
            return
        next_p = self.select_process()
        if self.current_process and self.current_process != next_p:
            self.clock += self.context_switch_time
        self.current_process = next_p
        self.current_start = self.clock
        next_p.state = State.RUNNING
        if next_p.start_time == -1:
            next_p.start_time = self.clock
            next_p.response_time = self.clock - next_p.arrival_time

        run_time = next_p.remaining_cpu
        if self.algorithm == "RR":
            run_time = min(run_time, self.quantum)
            heapq.heappush(self.event_queue, (self.clock + self.quantum, self.counter, "PREEMPT", next_p))
            self.counter += 1
        heapq.heappush(self.event_queue, (self.clock + run_time, self.counter, "CPU_COMPLETE", next_p))
        self.counter += 1

    def add_to_ready(self, p):
        self.ready_queue.append(p)

    def select_process(self):
        if self.algorithm in ["FCFS", "RR"]:
            return self.ready_queue.pop(0)
        elif self.algorithm == "SJF":
            min_p = min(self.ready_queue, key=lambda p: (p.cpu_burst, p.arrival_time))
        elif self.algorithm == "SRTF":
            min_p = min(self.ready_queue, key=lambda p: (p.remaining_cpu, p.arrival_time))
        elif "PRIORITY" in self.algorithm:
            min_p = min(self.ready_queue, key=lambda p: (p.current_priority, p.arrival_time))
        self.ready_queue.remove(min_p)
        return min_p

    def should_preempt(self, new_p, current):
        if self.algorithm == "SRTF":
            return new_p.remaining_cpu < current.remaining_cpu
        elif self.algorithm == "PRIORITY_PRE":
            return new_p.current_priority < current.current_priority
        return False

    def complete_process(self, p):
        p.state = State.TERMINATED
        p.completion_time = self.clock
        p.turnaround_time = p.completion_time - p.arrival_time
        p.waiting_time = p.turnaround_time - p.cpu_burst - p.io_burst
        self.completed.append(p)