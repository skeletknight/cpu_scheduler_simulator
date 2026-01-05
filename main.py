# src/main.py
import argparse
from simulator import Simulator
from process_generator import generate_synthetic, load_trace
from metrics import calculate_metrics
import os

def run_simulation(algorithm, processes, quantum=None, num_cpus=1):
    sim = Simulator(algorithm, processes, quantum=quantum, num_cpus=num_cpus)
    completed, total_time, gantt = sim.run()
    metrics = calculate_metrics(completed, total_time, num_cpus)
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
        print(f"  {k}: {v:.2f}")

    os.makedirs('results', exist_ok=True)
    # Note: plot_gantt not called/upgraded for multicore – per your request

if __name__ == "__main__":
    main()