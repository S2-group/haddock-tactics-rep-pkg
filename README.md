# Can Lab Measurements Guide Energy-Efficient Scientific Software? An Experiment and a Focus Group on HADDOCK

This is the replication package of the paper:

> **Can Lab Measurements Guide Energy-Efficient Scientific Software? An Experiment and a Focus Group on HADDOCK**

## Overview of the study

The study has two phases:

1. **Controlled experiment.** We run two standard HADDOCK3 workflows, docking protein-protein (DPP) and docking antibody-antigen (DAA), with 4, 8, 16, and 32 vCPUs. We measure energy consumption (RQ1), and execution time, CPU utilization, and memory usage (RQ2).
2. **Tactics definition and assessment.** From the execution traces of the experiment and the code of HADDOCK, we define eight tactics (T1–T8) for energy efficiency and performance. We assess their applicability, expected effort, and originality in a focus group with the HADDOCK development team.

## Structure of the repository

| Path | Content |
|---|---|
| `data/` | Measurements of the experiment, and transcript and form answers of the focus group |
| `runs/` | Logs, `perf` measurements, and execution traces of the individual runs |
| `notebooks/` | Jupyter notebooks and Python modules for the data analysis |
| `figs/` | Figures 3 and 4 of the paper |
| `cli/` | Command-line tool used to launch and monitor the runs and to retrieve the measurements |
| `TACTICS.pdf` | Detailed description of each tactic (context, description, related literature) and its assessment by the HADDOCK team |
| `requirements.txt` | Python packages required for the data analysis |

### `data/`

- `gl5_*.txt`, `gl6_*.txt`, `ss2_*.txt`: raw output of the Slurm accounting command (`sacct`) for each of the three worker nodes (`ss2` is the node `superserver2`).
- `data_daa.csv`, `data_dpp.csv`: measurements of the completed runs of each workflow, extracted from the raw files by `notebooks/Remove_Outliers.ipynb`.
- `Focus Group - HADDOCK.csv`: answers to the form that the participants filled out after the focus group, identified by their role, on a scale from 1 (minimal) to 5 (extensive). Some ratings differ from Table 4 of the paper: when a rating disagrees with what the participant stated during the discussion, the paper reports the latter.
- `transcript.docx`: anonymized transcript of the focus group. It was generated automatically from the recording, so it contains transcription errors and does not label the speakers. The only exceptions are the passages quoted in the paper, which we marked afterwards with the role of the speaker, e.g., `[Product Owner, quoted in the paper: ...]`; the paper lightly edits these quotations for readability. Discussions unrelated to this study are omitted and marked with `[Omitted: ...]`. Names of people and other identifying details are replaced with placeholders in square brackets, e.g., `[Product Owner]` or `[Researcher 1]`.

Columns of `data_daa.csv` and `data_dpp.csv`:

| Column | Description | Unit |
|---|---|---|
| `Workflow` | `daa` or `dpp` | |
| `NCPUS` | Number of vCPUs | |
| `ConsumedEnergy` | Energy of CPU and memory reported by Slurm | MJ (DAA), kJ (DPP) |
| `Elapsed` | Execution time | s |
| `AveRSS` | Memory usage (Resident Set Size) | GB |
| `SystemCPU`, `UserCPU` | CPU time in system and user mode | s |
| `AveCPU` | CPU utilization relative to the allocated vCPUs | % |

**From 145 to 99 runs.** The CSV files contain the 145 completed runs considered in the paper, plus one DPP run with 2 vCPUs that is not part of the experiment. Slurm did not record the energy consumption of the 46 runs executed on `superserver2`. In the CSV files, the `ConsumedEnergy` and `AveRSS` values of these runs are therefore not valid (`ConsumedEnergy` holds their memory usage in KB, so it is larger than 10<sup>5</sup>). `RQ1-2.ipynb` discards them with a z-score filter on `ConsumedEnergy`, which removes exactly these 46 runs and no run of the other two nodes. The result is the final dataset of 99 runs (47 DAA, 52 DPP).

### `runs/`

The names follow the pattern `run.<workflow>-local-nc<vCPUs>_<node>-<trial>`. For example, `run.dpp-local-nc16_gl5-33` is trial 33 of DPP with 16 vCPUs on the node `gl5`. Each run has up to three folders:

- `run.<...>/`: the HADDOCK log (`log`).
- `run.<...>.cfg.info/`: data collected on the worker node during the run:
  - `perf_stat.txt`: energy of the CPU (`energy-pkg`) and memory (`energy-ram`) measured by `perf`, used in the paper to cross-check the values of Slurm;
  - `proc_utilization.log`, `mem_utilization.log`: overall and per-vCPU utilization and memory utilization, sampled every 5 seconds with `sar`;
  - `cpu_frequency.log`: frequency of each vCPU, sampled every 5 seconds from `/proc/cpuinfo`;
  - `haddock.output.log`: output of HADDOCK;
  - `nodes_info.*.txt`, `proc_info.*.txt`: state of the node before and after the run.
- `run.<...>.cfg.parsed/`: the same traces in CSV format (`cpu_utilization.csv`, `cpu.csv` for the frequency, `memory.csv`), the start and end time of each HADDOCK module (`steps.csv`), and plots of the traces.

Not all folders contain all files. For the 99 analyzed runs, `perf_stat.txt` and `steps.csv` are always available, while the utilization, memory, and frequency traces are available for 52 runs, which cover all combinations of workflow and number of vCPUs (4–9 runs each). They are missing for 47 runs on the node `gl6`.

The folder also contains runs that are not part of the dataset, such as warm-up runs (`.warmup`), runs with 2 vCPUs, runs on the node `gl2`, and incomplete runs. The runs of the dataset are those listed as `COMPLETED` in the raw files of `data/`.

### `notebooks/`

| File | Purpose |
|---|---|
| `RQ1-2.ipynb` | **Main analysis of the paper**: descriptive statistics, Shapiro-Wilk tests and Q-Q plots, Kruskal-Wallis and Conover tests with Holm correction, and Cliff's delta |
| `SingleRunAnalysis.ipynb` | CPU utilization plots of a single run (Figures 3 and 4) |
| `Remove_Outliers.ipynb` | Generates `data_daa.csv` and `data_dpp.csv` from the raw files; despite its name, it does not remove any run |
| `Mean_Comparison.ipynb` | Comparison of the CPU utilization reported by `sar` and Slurm |
| `parse_slurm.py` | Parsing of the Slurm data and statistical tests |
| `run_analysis.py` | Plots of the execution traces |

### `cli/`

The tool is described in [`cli/README.md`](cli/README.md). It is provided for reference: it depends on our cluster and on experiment definitions (the `examples` package) that are not included here, so it cannot be run as is. It is not needed to replicate the data analysis.

## Where to find the results of the paper

| Paper | Source |
|---|---|
| Table 1 (energy), Table 2 (execution time), Table 3 (CPU and memory) | `notebooks/RQ1-2.ipynb` |
| Statistical tests of RQ1 and RQ2 | `notebooks/RQ1-2.ipynb` |
| Figures 3 and 4 (CPU utilization of a DPP run with 16 vCPUs) | `notebooks/SingleRunAnalysis.ipynb`, run `run.dpp-local-nc16_gl5-33`; output in `figs/` |
| CPU frequency of the same run (observation O3) | `TACTICS.pdf` (Figure 2); data in `runs/run.dpp-local-nc16_gl5-33.cfg.parsed/cpu.csv` |
| Energy measured by `perf` (threats to validity) | `runs/*.cfg.info/perf_stat.txt` |
| Table 4 (ratings of the tactics) | `data/Focus Group - HADDOCK.csv`, adjusted with the discussion (see above) |
| Detailed assessment of the tactics | `TACTICS.pdf` |
| Themes and quotations of the focus group | `data/transcript.docx` |

## Replicating the analysis

### Setup

Python 3 is required (we used Python 3.12). From the root of this repository:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook
```

### Phase 1: tables and statistical tests

Open `notebooks/RQ1-2.ipynb` and run all the cells. The notebook reads the CSV files in `data/`, so there is no need to run `Remove_Outliers.ipynb` first. Running it overwrites the CSV files with the same runs, possibly in a different order, which does not affect the results.

### Phase 2: execution traces

Open `notebooks/SingleRunAnalysis.ipynb`. To reproduce Figures 3 and 4, select the run explicitly, as the order of `dirs` depends on the file system:

```python
ra.set_globals('../runs/run.dpp-local-nc16_gl5-33.cfg.parsed')
ra.gen_avg_cpu_plot()      # Figure 3 -> figs/run_avg_cpu_util_all.pdf
ra.gen_avg_cpu_per_core()  # Figure 4 -> figs/run_avg_cpu_util_every.pdf
```

To plot the CPU frequency, call `ra.gen_avg_frequency_plot()`, which saves `run_avg_cpu_freq.pdf` in the folder of the run. To analyze another run, pass the path of any `.parsed` folder that contains the traces.
