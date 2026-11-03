import os

os.makedirs("traces", exist_ok=True)

with open("traces/loop_heavy_test.txt", "w") as f:
    pc_outer_loop = 0x402000
    pc_inner_loop = 0x402020
    
    # simulates nested loops where branch outcomes are reliably repeated
    for _ in range(500):
        for i in range(20):
            outer_taken = 0 if i == 19 else 1
            f.write(f"0x{pc_outer_loop:x} {outer_taken}\n")
            
            for j in range(50):
                inner_taken = 0 if j == 49 else 1
                f.write(f"0x{pc_inner_loop:x} {inner_taken}\n")

print("Generated traces/loop_heavy_test.txt successfully.")
