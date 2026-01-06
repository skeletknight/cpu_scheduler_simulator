# src/main.py
import argparse
from simulator import Simulator
from process_generator import generate_synthetic, load_trace
from metrics import calculate_metrics
import os

def run_simulation(algorithm, processes, quantum=None, num_cpus=1):
    sim = Simulator(algorithm, processes, quantum=quantum, num_cpus=num_cpus)
    completed, total_time, gantt = sim.run()
    metrics = calculate_metrics(completed, total_time, num_cpus=num_cpus, algorithm=algorithm)
    return metrics, gantt

def main():
    parser = argparse.ArgumentParser(description='CPU Scheduler Simulation')
    parser.add_argument('--algorithm', required=True,
                        choices=['FCFS', 'SJF', 'SRTF', 'RR', 'PRIORITY', 'PRIORITY_PRE',
                                 'MLFQ', 'CFS', 'EDF'])
    parser.add_argument('--workload', default='synthetic', choices=['synthetic', 'trace'])
    parser.add_argument('--trace_file', type=str)
    parser.add_argument('--num_processes', type=int, default=500)
    parser.add_argument('--quantum', type=int, default=20)
    parser.add_argument('--num_cpus', type=int, default=1)
    args = parser.parse_args()

    if args.workload == 'synthetic':
        processes = generate_synthetic(args.num_processes)
    else:
        if not args.trace_file:
            print("Trace file required for --workload trace")
            return
        processes = load_trace(args.trace_file)

    metrics, gantt = run_simulation(
        args.algorithm, processes,
        quantum=args.quantum if args.algorithm in ['RR', 'CFS'] else None,
        num_cpus=args.num_cpus
    )

    print(f"Metrics for {args.algorithm} ({args.num_cpus} CPUs):")
    for k, v in metrics.items():
        if k in ['missed_pids']:  # Skip printing list
            continue
        print(f"  {k}: {v:.2f}" if isinstance(v, float) else f"  {k}: {v}")

    # Deadline miss warning for EDF
    if args.algorithm.upper() == "EDF":
        misses = metrics.get('deadline_misses', 0)
        if misses > 0:
            print(f"\n!!! WARNING: {misses} process(es) MISSED their deadline!")
            print(f"    Missed PIDs: {metrics.get('missed_pids', [])}")
            print(f"    Miss rate: {metrics.get('deadline_miss_rate', 0):.2f}%")
        else:
            print("\nAll processes met their deadlines!")

if __name__ == "__main__":
    main()