import random

# creates a traces directory if it doesn't already exist
import os
os.makedirs("traces", exist_ok=True)

with open("traces/control_heavy_test.txt", "w") as f:
    pc_loop = 0x401000
    pc_control = 0x405000
    
    for _ in range(5000):
        # simulates a loop with high predictability: 9 taken, 1 not taken
        for i in range(10):
            outcome = 0 if i == 9 else 1
            f.write(f"0x{pc_loop + (i * 4):x} {outcome}\n")
        
        # simulates control-heavy code
        for _ in range(5):
            outcome = random.choice([0, 1])
            f.write(f"0x{pc_control + random.randint(0, 16):x} {outcome}\n")

print("Generated traces/control_heavy_test.txt successfully.")