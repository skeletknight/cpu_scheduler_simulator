# src/metrics.py
def calculate_metrics(completed_processes, total_time, num_cpus=1, algorithm=""):
    if not completed_processes:
        return {}
    n = len(completed_processes)
    avg_turnaround = sum(p.turnaround_time for p in completed_processes) / n
    avg_waiting = sum(p.waiting_time for p in completed_processes) / n
    avg_response = sum(p.response_time for p in completed_processes) / n
    cpu_util = sum(p.cpu_burst for p in completed_processes) / (total_time * num_cpus) * 100 if total_time > 0 else 0
    throughput = n / total_time if total_time > 0 else 0
    
    # Jain's Fairness Index
    x = [p.turnaround_time / (p.cpu_burst + p.io_burst + 1e-6) for p in completed_processes]
    sum_x = sum(x)
    sum_x2 = sum(xi ** 2 for xi in x)
    fairness = (sum_x ** 2) / (n * sum_x2) if sum_x2 > 0 else 1

    metrics = {
        'avg_turnaround': avg_turnaround,
        'avg_waiting': avg_waiting,
        'avg_response': avg_response,
        'cpu_utilization': cpu_util,
        'throughput': throughput,
        'fairness': fairness
    }

    # Only check deadlines for EDF
    if algorithm.upper() == "EDF":
        missed = [p for p in completed_processes if hasattr(p, 'missed_deadline') and p.missed_deadline]
        metrics['deadline_misses'] = len(missed)
        metrics['deadline_miss_rate'] = len(missed) / n * 100 if n > 0 else 0
        metrics['missed_processes'] = [p.pid for p in missed]

    return metrics