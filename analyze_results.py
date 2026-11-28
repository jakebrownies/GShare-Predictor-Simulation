import subprocess
import os
import pathlib
import pandas as pd
import matplotlib.pyplot as plt

project_root = pathlib.Path(__file__).resolve().parent.parent

simulator_path = str(project_root / "simulator")
traces = {
    "Control-Heavy": str(project_root / "traces" / "control_heavy_test.txt"),
    "Loop-Heavy": str(project_root / "traces" / "loop_heavy_test.txt"),
    "Correlated": str(project_root / "traces" / "correlated_test.txt"),
    "High-Entropy": str(project_root / "traces" / "high_entropy_test.txt"),
}
ghr_range = range(2, 25)    # changed from 2-16 bits to 2-24 bits
insts_per_branch = 4
flush_penalties = [10, 15, 20]

os.makedirs(project_root / "results", exist_ok=True)


def calc_analytical_ipc(total_branches: int, mispredictions: int, penalty: int) -> float:
    total_insts = total_branches * insts_per_branch
    cycles = total_insts + (mispredictions * penalty)
    return (total_insts / cycles) if cycles > 0 else 0.0


for workload_name, trace_file in traces.items():
    if not os.path.exists(trace_file):
        print(f"Skipping {workload_name}: trace not found at {trace_file}")
        continue

    print(f"\nRunning sweep for {workload_name} workload...")
    results = []

    for bits in ghr_range:
        cmd = [simulator_path, trace_file, str(bits)]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            output = res.stdout.strip()

            # parses CSV key-value line output from main.c
            parts = {}
            for item in output.split(','):
                key, val = item.split(':')
                parts[key] = val.replace('%', '')

            total_branches = int(parts['Total_Branches'])
            misp_rate = float(parts['Misprediction_Rate'])
            est_mispreds = round((misp_rate / 100.0) * total_branches)

            row = {
                'GHR_Bits': int(parts['GHR_Bits']),
                'Total_Branches': total_branches,
                'Misprediction_Rate': misp_rate,
                'PHT_Utilization': float(parts['PHT_Utilization']),
                'Destructive_Aliases': int(parts['Destructive_Aliases']),
                'Constructive_Aliases': int(parts['Constructive_Aliases']),
                'Transient_Rate': float(parts['Transient_Rate']),
                'Steady_Rate': float(parts['Steady_Rate']),
                'Estimated_IPC': float(parts['Estimated_IPC']),
                'Ctr0_StrongNT': int(parts.get('Ctr0_StrongNT', 0)),
                'Ctr1_WeakNT': int(parts.get('Ctr1_WeakNT', 0)),
                'Ctr2_WeakT': int(parts.get('Ctr2_WeakT', 0)),
                'Ctr3_StrongT': int(parts.get('Ctr3_StrongT', 0)),
            }

            for pen in flush_penalties:
                row[f'IPC_Flush{pen}'] = round(
                    calc_analytical_ipc(total_branches, est_mispreds, pen), 4
                )

            results.append(row)
        except subprocess.CalledProcessError as e:
            print(f"Error at {bits} bits: {e.stderr}")

    if results:
        # creating dataframe and saving to CSV
        df = pd.DataFrame(results)
        slug = workload_name.lower().replace('-', '_')
        csv_filename = project_root / "results" / f"{slug}_summary1.csv"
        df.to_csv(csv_filename, index=False)
        print(f"Saved {csv_filename}")

        # plotting the misprediction rate and IPC trade-offs
        fig, ax1 = plt.subplots(figsize=(9, 5))

        ax1.set_title(f'GShare Trade-offs: {workload_name} Workload', fontsize=12, fontweight='bold')
        ax1.set_xlabel('GHR Length (Bits)', fontsize=10)
        ax1.set_ylabel('Misprediction Rate (%)', color='tab:red', fontsize=10)
        ax1.plot(df['GHR_Bits'], df['Misprediction_Rate'], color='tab:red', marker='o', linewidth=2, label='Misprediction Rate')
        ax1.tick_params(axis='y', labelcolor='tab:red')

        ax2 = ax1.twinx()
        ax2.set_ylabel('Estimated IPC', color='tab:blue', fontsize=10)
        ax2.plot(df['GHR_Bits'], df['Estimated_IPC'], color='tab:blue', marker='s', linestyle='--', linewidth=2, label='Estimated IPC (15-cycle)')
        ax2.tick_params(axis='y', labelcolor='tab:blue')

        ax1.grid(True, linestyle=':', alpha=0.7)
        plt.tight_layout()

        plot_filename = project_root / "results" / f"{slug}_analysis1.png"
        plt.savefig(plot_filename, dpi=300)
        print(f"Saved plot to {plot_filename}")
        plt.close()

        # generates another chart for transient vs steady-state misprediction rate & flush sensitivity
        fig, (ax_top, ax_bot) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)

        ax_top.set_title(f'Warm-Up vs. Steady-State & Flush Sensitivity: {workload_name}', fontsize=11, fontweight='bold')
        ax_top.plot(df['GHR_Bits'], df['Transient_Rate'], marker='^', label='Transient Rate')
        ax_top.plot(df['GHR_Bits'], df['Steady_Rate'], marker='v', label='Steady-State Rate')
        ax_top.set_ylabel('Misprediction Rate (%)')
        ax_top.grid(True, linestyle=':', alpha=0.7)
        ax_top.legend()

        for pen in flush_penalties:
            ax_bot.plot(df['GHR_Bits'], df[f'IPC_Flush{pen}'], marker='o', label=f'IPC ({pen}-cycle flush)')
        ax_bot.set_xlabel('GHR Length (Bits)')
        ax_bot.set_ylabel('Analytical IPC')
        ax_bot.grid(True, linestyle=':', alpha=0.7)
        ax_bot.legend()

        plt.tight_layout()
        detail_plot = project_root / "results" / f"{slug}_warm_flush.png"
        plt.savefig(detail_plot, dpi=300)
        print(f"Saved plot to {detail_plot}")
        plt.close()

print("\nAll simulations and analyses completed successfully.")
