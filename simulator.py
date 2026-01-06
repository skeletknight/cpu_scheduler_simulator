# src/simulator.py
import heapq
from process import Process, State

class Simulator:
    def __init__(self, algorithm, processes, context_switch=2, quantum=20,
                 age_interval=100, num_cpus=1, tick_interval=4):
        self.algorithm = algorithm.upper()
        self.processes = {p.pid: p for p in processes}
        self.num_cpus = num_cpus
        self.clock = 0
        self.event_queue = []
        self.ready_queues = [[] for _ in range(num_cpus)]
        self.current_processes = [None] * num_cpus
        self.cpu_assignments = {}  # p → cpu_id
        self.current_start = [0] * num_cpus
        self.context_switch_time = context_switch
        self.quantum = quantum
        self.age_interval = age_interval
        self.tick_interval = tick_interval
        self.gantt = []  # (start, end, pid, cpu_id)
        self.completed = []
        self.counter = 0

        self.use_heap = self.algorithm in ['CFS', 'EDF']
        self.num_levels = 3 if self.algorithm == 'MLFQ' else 0
        self.quanta = [8, 16, 0] if self.algorithm == 'MLFQ' else []  # last level FCFS

        # Initial arrivals
        for p in processes:
            heapq.heappush(self.event_queue, (p.arrival_time, self.counter, "ARRIVAL", p))
            self.counter += 1

        if "PRIORITY" in self.algorithm:
            heapq.heappush(self.event_queue, (self.age_interval, self.counter, "AGING", None))
            self.counter += 1
        if self.algorithm == 'CFS':
            heapq.heappush(self.event_queue, (self.tick_interval, self.counter, "TICK", None))
            self.counter += 1

    def get_least_loaded_cpu(self):
        loads = [len(self.ready_queues[i]) + (1 if self.current_processes[i] else 0)
                 for i in range(self.num_cpus)]
        return loads.index(min(loads))

    def add_to_ready(self, p, cpu_id=None):
        if cpu_id is None:
            cpu_id = self.get_least_loaded_cpu()
        if self.use_heap:
            key = ((p.vruntime, p.arrival_time, p.pid, p) if self.algorithm == 'CFS'
                   else (p.deadline, p.arrival_time, p.pid, p))
            heapq.heappush(self.ready_queues[cpu_id], key)
        else:
            self.ready_queues[cpu_id].append(p)

    def select_process(self, cpu_id):
        q = self.ready_queues[cpu_id]
        if not q:
            return None
        if self.use_heap:
            _, _, _, p = heapq.heappop(q)
            return p
        elif self.algorithm in ["FCFS", "RR"]:
            return q.pop(0)
        elif self.algorithm == "SJF":
            p = min(q, key=lambda pr: (pr.cpu_burst, pr.arrival_time))
        elif self.algorithm == "SRTF":
            p = min(q, key=lambda pr: (pr.remaining_cpu, pr.arrival_time))
        elif "PRIORITY" in self.algorithm:
            p = min(q, key=lambda pr: (pr.current_priority, pr.arrival_time))
        elif self.algorithm == 'MLFQ':
            p = min(q, key=lambda pr: (pr.level, pr.arrival_time))
        else:
            p = q.pop(0)
        q.remove(p)
        return p

    def should_preempt(self, new_p, current_p):
        if current_p is None:
            return False
        if self.algorithm == "SRTF":
            return new_p.remaining_cpu < current_p.remaining_cpu
        if self.algorithm == "PRIORITY_PRE":
            return new_p.current_priority < current_p.current_priority
        if self.algorithm == "EDF":
            return new_p.deadline < current_p.deadline
        if self.algorithm == "CFS":
            return new_p.vruntime < current_p.vruntime
        if self.algorithm == "MLFQ":
            return new_p.level < current_p.level
        return False

    def try_dispatch(self):
        for cpu_id in range(self.num_cpus):
            if self.current_processes[cpu_id] is None and self.ready_queues[cpu_id]:
                p = self.select_process(cpu_id)
                if p:
                    self.dispatch(p, cpu_id)

    def dispatch(self, p, cpu_id):
        self.current_processes[cpu_id] = p
        self.cpu_assignments[p] = cpu_id
        self.current_start[cpu_id] = self.clock
        p.state = State.RUNNING
        if p.start_time == -1:
            p.start_time = self.clock
            p.response_time = self.clock - p.arrival_time

        run_time = p.remaining_cpu
        push_preempt = False
        if self.algorithm == "RR":
            run_time = min(run_time, self.quantum)
            push_preempt = True
        elif self.algorithm == "CFS":
            run_time = min(run_time, self.quantum)
            push_preempt = True
        elif self.algorithm == "MLFQ":
            q = self.quanta[p.level]
            if q > 0:
                run_time = min(run_time, q)
                push_preempt = True

        if push_preempt:
            heapq.heappush(self.event_queue, (self.clock + run_time, self.counter, "PREEMPT", p))
            self.counter += 1
        heapq.heappush(self.event_queue, (self.clock + p.remaining_cpu, self.counter, "CPU_COMPLETE", p))
        self.counter += 1

    def preempt(self, p):
        cpu_id = self.cpu_assignments.get(p)
        if cpu_id is None or self.current_processes[cpu_id] != p:
            return
        self.gantt.append((self.current_start[cpu_id], self.clock, p.pid, cpu_id))
        if self.algorithm == "MLFQ":
            p.level = min(p.level + 1, self.num_levels - 1)
        p.state = State.READY
        self.add_to_ready(p, cpu_id)
        del self.cpu_assignments[p]
        self.current_processes[cpu_id] = None

    # Event handlers...
    def run(self):
        while self.event_queue:
            time, _, event_type, obj = heapq.heappop(self.event_queue)
            # Advance all running processes
            executed = time - self.clock
            for cp in [p for p in self.current_processes if p]:
                cp.remaining_cpu -= executed
                if self.algorithm == 'CFS':
                    cp.vruntime += executed * 1024 / cp.weight
            self.clock = time

            if event_type == "ARRIVAL":
                p = obj
                p.state = State.READY
                cpu_id = self.get_least_loaded_cpu()
                self.add_to_ready(p, cpu_id)
                current = self.current_processes[cpu_id]
                if current is None:
                    self.try_dispatch()
                elif self.should_preempt(p, current):
                    self.preempt(current)
                    self.try_dispatch()

            elif event_type == "CPU_COMPLETE":
                p = obj
                cpu_id = self.cpu_assignments.get(p)
                if cpu_id is not None and self.current_processes[cpu_id] == p:
                    self.gantt.append((self.current_start[cpu_id], self.clock, p.pid, cpu_id))
                    del self.cpu_assignments[p]
                    self.current_processes[cpu_id] = None
                    if p.io_burst > 0:
                        p.state = State.WAITING
                        heapq.heappush(self.event_queue, (self.clock + p.io_burst, self.counter, "IO_COMPLETE", p))
                        self.counter += 1
                    else:
                        self.complete_process(p)
                    self.try_dispatch()

            elif event_type == "IO_COMPLETE":
                self.complete_process(obj)

            elif event_type == "PREEMPT":
                self.preempt(obj)
                self.try_dispatch()

            elif event_type == "AGING":
                for q in self.ready_queues:
                    for item in q:
                        p = item[3] if self.use_heap else item
                        p.current_priority = max(1, p.current_priority - 1)
                if len(self.completed) < len(self.processes):
                    heapq.heappush(self.event_queue, (self.clock + self.age_interval, self.counter, "AGING", None))
                    self.counter += 1

            elif event_type == "TICK":  # CFS fairness check
                for cpu_id in range(self.num_cpus):
                    current = self.current_processes[cpu_id]
                    if current and self.ready_queues[cpu_id]:
                        min_key = self.ready_queues[cpu_id][0]
                        if min_key[0] < current.vruntime:
                            self.preempt(current)
                            self.try_dispatch()
                if len(self.completed) < len(self.processes):
                    heapq.heappush(self.event_queue, (self.clock + self.tick_interval, self.counter, "TICK", None))
                    self.counter += 1

        return self.completed, self.clock, self.gantt

    def complete_process(self, p):
        p.state = State.TERMINATED
        p.completion_time = self.clock
        p.turnaround_time = self.clock - p.arrival_time
        p.waiting_time = p.turnaround_time - p.cpu_burst - p.io_burst

        # Deadline miss detection — MUST check p.deadline is not None
        p.missed_deadline = False
        if p.deadline is not None:
            if self.clock > p.deadline:
                p.missed_deadline = True

        self.completed.append(p)    