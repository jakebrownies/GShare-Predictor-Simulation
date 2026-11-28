import os
import random


def generate_control_heavy(out_dir: str = "traces", seed: int = 42) -> str:
    rng = random.Random(seed)
    path = os.path.join(out_dir, "control_heavy_test.txt")
    with open(path, "w") as f:
        pc_loop = 0x401000
        pc_control = 0x405000

        for _ in range(5000):
            # simulates a loop with high predictability: 9 taken, 1 not taken
            for i in range(10):
                outcome = 0 if i == 9 else 1
                f.write(f"0x{pc_loop + (i * 4):x} {outcome}\n")

            # simulates control-heavy code
            for _ in range(5):
                outcome = rng.choice([0, 1])
                f.write(f"0x{pc_control + rng.randint(0, 16):x} {outcome}\n")
    return path


def generate_loop_heavy(out_dir: str = "traces") -> str:
    path = os.path.join(out_dir, "loop_heavy_test.txt")
    with open(path, "w") as f:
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
    return path


def generate_correlated(out_dir: str = "traces") -> str:
    path = os.path.join(out_dir, "correlated_test.txt")
    with open(path, "w") as f:
        pc_cond = 0x403000
        pc_dep = 0x403010

        for step in range(25000):
            cond = 1 if (step % 4) in (0, 1) else 0
            dep = cond
            f.write(f"0x{pc_cond:x} {cond}\n")
            f.write(f"0x{pc_dep:x} {dep}\n")
    return path


def generate_high_entropy(out_dir: str = "traces", seed: int = 42) -> str:
    rng = random.Random(seed)
    path = os.path.join(out_dir, "high_entropy_test.txt")
    with open(path, "w") as f:
        base_pc = 0x404000
        for _ in range(50000):
            pc = base_pc + (rng.randint(0, 31) * 4)
            outcome = 1 if rng.random() < 0.5 else 0
            f.write(f"0x{pc:x} {outcome}\n")
    return path


def main(out_dir: str = "traces", seed: int = 42) -> None:
    os.makedirs(out_dir, exist_ok=True)
    paths = [
        generate_control_heavy(out_dir, seed=seed),
        generate_loop_heavy(out_dir),
        generate_correlated(out_dir),
        generate_high_entropy(out_dir, seed=seed),
    ]
    for p in paths:
        print(f"Generated {p} successfully.")


if __name__ == "__main__":
    main()