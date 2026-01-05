# src/metrics.py (renamed from statistics.py)
def calculate_metrics(completed_processes, total_time):
    if not completed_processes:
        return {}
    n = len(completed_processes)
    avg_turnaround = sum(p.turnaround_time for p in completed_processes) / n
    avg_waiting = sum(p.waiting_time for p in completed_processes) / n
    avg_response = sum(p.response_time for p in completed_processes) / n
    cpu_util = sum(p.cpu_burst for p in completed_processes) / total_time * 100 if total_time > 0 else 0
    throughput = n / total_time if total_time > 0 else 0
    # Jain's Fairness
    x = [p.turnaround_time / (p.cpu_burst + p.io_burst) if (p.cpu_burst + p.io_burst) > 0 else 1 for p in completed_processes]
    sum_x = sum(x)
    sum_x2 = sum(xi ** 2 for xi in x)
    fairness = (sum_x ** 2) / (n * sum_x2) if sum_x2 > 0 else 1
    return {
        'avg_turnaround': avg_turnaround,
        'avg_waiting': avg_waiting,
        'avg_response': avg_response,
        'cpu_utilization': cpu_util,
        'throughput': throughput,
        'fairness': fairness
    }