# GShare-Predictor-Simulation
Created by Jacob Brown

GShare predictor scheme used on script-generated control-heavy and loop-heavy traces to gather misprediction, IPC, and PHT data across different GHR bit configurations (2–16-bit).

Start by creating virtual environment in directory:
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt

To begin simulation:
  make
  python3 trace_gen_control.py
  python3 trace_gen_loop.py
  python3 analyze_results.py

Results should be printed and line graph generated and displayed.
CSV files of results should also be generated.
