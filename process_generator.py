# src/process_generator.py
import random
from process import Process

def generate_synthetic(num_processes, mean_interarrival=20, mean_cpu=50, sigma_cpu=20,
                       io_min=10, io_max=100, pri_min=1, pri_max=10, use_expo_cpu=False):
    processes = []
    current_time = 0
    for i in range(num_processes):
        inter_arrival = random.expovariate(1 / mean_interarrival)
        arrival = current_time + inter_arrival
        current_time = arrival
        cpu = max(1, random.expovariate(1 / mean_cpu) if use_expo_cpu else random.gauss(mean_cpu, sigma_cpu))
        io = random.uniform(io_min, io_max)
        pri = random.randint(pri_min, pri_max)
        processes.append(Process(i + 1, int(arrival), int(cpu), int(io), pri))
    return processes

def load_trace(file_path):
    processes = []
    with open(file_path, 'r') as f:
        for line in f:
            if line.strip():
                parts = [int(x) for x in line.strip().split(',')]
                pid, arrival, cpu, io, pri = parts[:5]
                deadline = parts[5] if len(parts) > 5 else None
                processes.append(Process(pid, arrival, cpu, io, pri, deadline=deadline))
    return processes