# GShare-Predictor-Simulation
Created by Jacob Brown

GShare predictor scheme used on script-generated control-heavy and loop-heavy traces to gather misprediction, IPC, and PHT data across different GHR bit configurations (2–24-bit).

Start by creating virtual environment in directory:\
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt

To begin simulation:\
  make\
  python3 gen_traces (generates all .txt files for 4 different workload traces)\
  python3 analyze_results.py (generates CSV and graph images in results/ for the 4 trace types + warm-up/steady-state flush sensitivity)

Results should be printed and line graph generated and displayed.
CSV files of results should also be generated.
