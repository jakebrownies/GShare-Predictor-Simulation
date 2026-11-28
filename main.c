#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

// Gshare predictor
typedef struct {
    uint32_t ghr;
    uint32_t ghr_bits;
    uint32_t pht_size;
    uint32_t pht_mask;
    uint8_t *pht;

    // core metrics: total branches, misprediction count
    unsigned long long total_branches;
    unsigned long long mispredictions;

    // PHT warm-up metrics: (transient vs steady-state)
    unsigned long long warmup_branches;
    unsigned long long transient_branches;
    unsigned long long transient_mispredictions;
    unsigned long long steady_branches;
    unsigned long long steady_mispredictions;

    // PHT aliasing metrics (destructive vs constructive)
    unsigned long long destructive_aliases;
    unsigned long long constructive_aliases;

    // tracking arrays
    bool *pht_visited;
    bool *has_writer;
    uint32_t *last_writer_pc;
} GSharePredictor;

// Gshare predictor is initialized
GSharePredictor* gshare_init(uint32_t ghr_bits, unsigned long long warmup_branches) {
    GSharePredictor *pred = (GSharePredictor *)malloc(sizeof(GSharePredictor));
    if (!pred) return NULL;

    pred->ghr_bits = ghr_bits;
    pred->ghr = 0;
    pred->pht_size = 1U << ghr_bits;
    pred->pht_mask = pred->pht_size - 1U;

    pred->total_branches = 0;
    pred->mispredictions = 0;
    pred->warmup_branches = warmup_branches;
    pred->transient_branches = 0;
    pred->transient_mispredictions = 0;
    pred->steady_branches = 0;
    pred->steady_mispredictions = 0;
    pred->destructive_aliases = 0;
    pred->constructive_aliases = 0;

    pred->pht = (uint8_t *)malloc(pred->pht_size * sizeof(uint8_t));
    pred->pht_visited = (bool *)calloc(pred->pht_size, sizeof(bool));
    pred->has_writer = (bool *)calloc(pred->pht_size, sizeof(bool));
    pred->last_writer_pc = (uint32_t *)calloc(pred->pht_size, sizeof(uint32_t));

    if (!pred->pht || !pred->pht_visited || !pred->has_writer || !pred->last_writer_pc) {
        if (pred->pht) free(pred->pht);
        if (pred->pht_visited) free(pred->pht_visited);
        if (pred->has_writer) free(pred->has_writer);
        if (pred->last_writer_pc) free(pred->last_writer_pc);
        free(pred);
        return NULL;
    }

    // initializes 2-bit counters to weakly taken (2)
    for (uint32_t i = 0; i < pred->pht_size; i++) {
        pred->pht[i] = 2;
    }

    return pred;
}

void gshare_update(GSharePredictor *pred, unsigned long pc, bool actual_taken) {
    uint32_t index = (pc ^ pred->ghr) & pred->pht_mask;
    bool predicted_taken = (pred->pht[index] >= 2);
    bool is_misprediction = (predicted_taken != actual_taken);

    // marking PHT utilization
    pred->pht_visited[index] = true;

    // tracking aliasing
    if (pred->has_writer[index]) {
        if (pred->last_writer_pc[index] != (uint32_t)pc) {
            if (is_misprediction) {
                pred->destructive_aliases++;
            } else {
                pred->constructive_aliases++;
            }
        }
    }
    pred->has_writer[index] = true;
    pred->last_writer_pc[index] = (uint32_t)pc;

    // update branch counters (transient phase defaults to 1st 2000 branches)
    pred->total_branches++;
    if (pred->total_branches <= pred->warmup_branches) {
        pred->transient_branches++;
        if (is_misprediction) pred->transient_mispredictions++;
    } else {
        pred->steady_branches++;
        if (is_misprediction) pred->steady_mispredictions++;
    }

    if (is_misprediction) {
        pred->mispredictions++;
    }

    // update 2-bit saturating counter
    if (actual_taken) {
        if (pred->pht[index] < 3) pred->pht[index]++;
    } else {
        if (pred->pht[index] > 0) pred->pht[index]--;
    }

    // update GHR (Global History Register)
    pred->ghr = ((pred->ghr << 1) | (actual_taken ? 1U : 0U)) & pred->pht_mask;
}

// deallocate memory for Gshare
void gshare_free(GSharePredictor *pred) {
    if (pred) {
        if (pred->pht) free(pred->pht);
        if (pred->pht_visited) free(pred->pht_visited);
        if (pred->has_writer) free(pred->has_writer);
        if (pred->last_writer_pc) free(pred->last_writer_pc);
        free(pred);
    }
}

// reads trace file and simulates predictor
// Positional: <trace_file> <ghr_bits>
// Optional flags: [--warmup <branches>] [--penalty <cycles>]
int main(int argc, char *argv[]) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s <trace_file> <ghr_bits> [--warmup N] [--penalty C]\n", argv[0]);
        return 1;
    }

    const char *trace_filename = argv[1];
    int ghr_bits = atoi(argv[2]);
    unsigned long long warmup_branches = 2000;
    unsigned long long flush_penalty = 15;

    for (int i = 3; i < argc; i++) {
        if (strcmp(argv[i], "--warmup") == 0 && i + 1 < argc) {
            warmup_branches = strtoull(argv[++i], NULL, 10);
        } else if (strcmp(argv[i], "--penalty") == 0 && i + 1 < argc) {
            flush_penalty = strtoull(argv[++i], NULL, 10);
        } else {
            fprintf(stderr, "Unknown or incomplete argument: %s\n", argv[i]);
            return 1;
        }
    }

    FILE *file = fopen(trace_filename, "r");
    if (!file) {
        perror("Error opening trace file");
        return 1;
    }

    GSharePredictor *pred = gshare_init(ghr_bits, warmup_branches);
    if (!pred) {
        fprintf(stderr, "Error initializing predictor\n");
        fclose(file);
        return 1;
    }

    unsigned long pc;
    int actual_outcome;
    while (fscanf(file, "%lx %d", &pc, &actual_outcome) == 2) {
        gshare_update(pred, pc, actual_outcome != 0);
    }
    fclose(file);

    // calculate metrics
    double misprediction_rate = pred->total_branches > 0
        ? ((double)pred->mispredictions / pred->total_branches) * 100.0
        : 0.0;

    // PHT Utilization & counter saturation distribution
    unsigned long long visited_count = 0;
    unsigned long long ctr_counts[4] = {0, 0, 0, 0};
    for (uint32_t i = 0; i < pred->pht_size; i++) {
        if (pred->pht_visited[i]) visited_count++;
        if (pred->pht[i] < 4) ctr_counts[pred->pht[i]]++;
    }
    double pht_utilization = ((double)visited_count / pred->pht_size) * 100.0;

    // transient vs steady error rates calc
    double transient_rate = pred->transient_branches > 0
        ? ((double)pred->transient_mispredictions / pred->transient_branches) * 100.0
        : 0.0;
    double steady_rate = pred->steady_branches > 0
        ? ((double)pred->steady_mispredictions / pred->steady_branches) * 100.0
        : 0.0;

    // estimated IPC calc (assumes 4 instructions per branch, configurable flush_penalty)
    unsigned long long total_instructions = pred->total_branches * 4;
    unsigned long long stall_cycles = pred->mispredictions * flush_penalty;
    unsigned long long execution_cycles = total_instructions + stall_cycles;
    double estimated_ipc = execution_cycles > 0
        ? (double)total_instructions / execution_cycles
        : 0.0;

    // print output for analyze_results.py script to parse
    printf("GHR_Bits:%d,"
           "Total_Branches:%llu,"
           "Misprediction_Rate:%.4f%%,"
           "PHT_Utilization:%.2f%%,"
           "Destructive_Aliases:%llu,"
           "Constructive_Aliases:%llu,"
           "Transient_Rate:%.4f%%,"
           "Steady_Rate:%.4f%%,"
           "Estimated_IPC:%.4f,"
           "Ctr0_StrongNT:%llu,"
           "Ctr1_WeakNT:%llu,"
           "Ctr2_WeakT:%llu,"
           "Ctr3_StrongT:%llu\n",
           pred->ghr_bits,
           pred->total_branches,
           misprediction_rate,
           pht_utilization,
           pred->destructive_aliases,
           pred->constructive_aliases,
           transient_rate,
           steady_rate,
           estimated_ipc,
           ctr_counts[0],
           ctr_counts[1],
           ctr_counts[2],
           ctr_counts[3]);

    gshare_free(pred);
    return 0;
}
