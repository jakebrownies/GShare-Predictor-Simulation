import subprocess
import os
import pathlib
import pandas as pd
import matplotlib.pyplot as plt

project_root = pathlib.Path(__file__).resolve().parent.parent

simulator_path = str(project_root / "simulator")
traces = {
    "Control-Heavy": str(project_root / "traces" / "control_heavy_test.txt"),
    "Loop-Heavy": str(project_root / "traces" / "loop_heavy_test.txt")
}
ghr_range = range(2, 17)

os.makedirs(project_root / "results", exist_ok=True)

for workload_name, trace_file in traces.items():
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
            
            results.append({
                'GHR_Bits': int(parts['GHR_Bits']),
                'Misprediction_Rate': float(parts['Misprediction_Rate']),
                'PHT_Utilization': float(parts['PHT_Utilization']),
                'Destructive_Aliases': int(parts['Destructive_Aliases']),
                'Constructive_Aliases': int(parts['Constructive_Aliases']),
                'Transient_Rate': float(parts['Transient_Rate']),
                'Steady_Rate': float(parts['Steady_Rate']),
                'Estimated_IPC': float(parts['Estimated_IPC'])
            })
        except subprocess.CalledProcessError as e:
            print(f"Error at {bits} bits: {e.stderr}")

    if results:
        # creating dataframe and saving to CSV
        df = pd.DataFrame(results)
        csv_filename = f"results/{workload_name.lower().replace('-', '_')}_summary.csv"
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
        ax2.plot(df['GHR_Bits'], df['Estimated_IPC'], color='tab:blue', marker='s', linestyle='--', linewidth=2, label='Estimated IPC')
        ax2.tick_params(axis='y', labelcolor='tab:blue')

        ax1.grid(True, linestyle=':', alpha=0.7)
        plt.tight_layout()
        
        plot_filename = f"results/{workload_name.lower().replace('-', '_')}_analysis.png"
        plt.savefig(plot_filename, dpi=300)
        print(f"Saved plot to {plot_filename}")
        plt.close()

print("\nAll simulations and analyses completed successfully!")