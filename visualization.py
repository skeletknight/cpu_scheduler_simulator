# src/visualization.py (basic, no animation)
import matplotlib.pyplot as plt

def plot_gantt(gantt, output_file='gantt.png', first_n=20):
    fig, ax = plt.subplots(figsize=(10, 5))
    gantt = sorted(gantt, key=lambda x: x[0])
    colors = plt.cm.tab20.colors
    for i, (start, end, pid) in enumerate(gantt[:first_n]):
        ax.barh(0, end - start, left=start, height=0.5, color=colors[i % len(colors)])
        ax.text(start + (end - start) / 2, 0, f'P{pid}', va='center', ha='center')
    ax.set_xlabel('Time')
    ax.set_yticks([])
    ax.set_title('Gantt Chart')
    plt.savefig(output_file)
    plt.close()

def plot_bar_metrics(metrics_dict, output_file='bar_metrics.png'):
    algos = list(metrics_dict.keys())
    keys = ['avg_turnaround', 'avg_waiting', 'avg_response', 'cpu_utilization', 'throughput', 'fairness']
    fig, axs = plt.subplots(2, 3, figsize=(15, 10))
    for i, key in enumerate(keys):
        ax = axs[i // 3, i % 3]
        values = [metrics_dict[algo][key] for algo in algos]
        ax.bar(algos, values)
        ax.set_title(key.replace('_', ' ').title())
    plt.tight_layout()
    plt.savefig(output_file)
    plt.close()