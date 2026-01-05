# src/main.py (command-line, no interactive)
import argparse
from simulator import Simulator
from process_generator import generate_synthetic, load_trace
from metrics import calculate_metrics
from visualization import plot_gantt
import os

def run_simulation(algorithm, processes, quantum=None):
    sim = Simulator(algorithm, processes, quantum=quantum)
    completed, total_time, gantt = sim.run()
    metrics = calculate_metrics(completed, total_time)
    return metrics, gantt

def main():
    parser = argparse.ArgumentParser(description='CPU Scheduler Simulation')
    parser.add_argument('--algorithm', required=True, choices=['FCFS', 'SJF', 'SRTF', 'RR', 'PRIORITY', 'PRIORITY_PRE'])
    parser.add_argument('--workload', default='synthetic', choices=['synthetic', 'trace'])
    parser.add_argument('--trace_file', type=str)
    parser.add_argument('--num_processes', type=int, default=500)
    parser.add_argument('--quantum', type=int, default=20)
    args = parser.parse_args()

    if args.workload == 'synthetic':
        processes = generate_synthetic(args.num_processes)
    else:
        if not args.trace_file:
            print("Trace file required")
            return
        processes = load_trace(args.trace_file)

    metrics, gantt = run_simulation(args.algorithm, processes, quantum=args.quantum if args.algorithm == 'RR' else None)

    print(f"Metrics for {args.algorithm}:")
    for k, v in metrics.items():
        print(f"{k}: {v:.2f}")

    os.makedirs('results', exist_ok=True)
    plot_gantt(gantt, 'results/gantt.png')

if __name__ == "__main__":
    main()